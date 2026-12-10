package testing

import (
	"bytes"
	"encoding/json"
	"fmt"
	"mime"
	"regexp"
	"strings"
	"time"

	"github.com/meter-peter/driveby/driveby-cli/internal/spec"
)

// Response conformance for P006 (added in the 2026-12 revision).
//
// A documented status code is necessary but not sufficient: the response must
// also carry a declared media type and, for JSON media types, a body that
// validates against the declared schema. Violations fail the operation.

const maxSchemaDepth = 32
const maxArrayItemsChecked = 50

var uuidRegex = regexp.MustCompile(`^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$`)

// lookupResponse returns the response definition for a status code: the exact
// code first, then its range key (e.g. "4XX").
func lookupResponse(op *spec.Operation, status int) (*spec.Response, bool) {
	if op == nil || op.Responses == nil {
		return nil, false
	}
	if r, ok := op.Responses[fmt.Sprintf("%d", status)]; ok {
		return r, true
	}
	rangeKey := fmt.Sprintf("%dXX", status/100)
	for _, k := range []string{rangeKey, strings.ToLower(rangeKey)} {
		if r, ok := op.Responses[k]; ok {
			return r, true
		}
	}
	return nil, false
}

func isJSONMediaType(mt string) bool {
	return mt == "application/json" || strings.HasSuffix(mt, "+json")
}

// matchMediaType returns the declared media type that covers the actual one.
func matchMediaType(actual string, declared map[string]*spec.MediaType) (string, *spec.MediaType, bool) {
	for _, kv := range spec.Sorted(declared) {
		if strings.EqualFold(kv.Key, actual) {
			return kv.Key, kv.Value, true
		}
	}
	for _, kv := range spec.Sorted(declared) {
		d := strings.ToLower(kv.Key)
		if d == "*/*" {
			return kv.Key, kv.Value, true
		}
		if strings.HasSuffix(d, "/*") && strings.HasPrefix(actual, strings.TrimSuffix(d, "*")) {
			return kv.Key, kv.Value, true
		}
	}
	return "", nil, false
}

// CheckResponseConformance validates media type and body of a response whose
// status code is documented. It returns violations (empty means conforming).
func CheckResponseConformance(op *spec.Operation, status int, contentType string, body []byte) []string {
	def, ok := lookupResponse(op, status)
	if !ok || def == nil || len(def.Content) == 0 {
		return nil // nothing declared about the body
	}
	if len(bytes.TrimSpace(body)) == 0 {
		return nil // an empty body is not checked against a schema
	}
	mt, _, err := mime.ParseMediaType(contentType)
	if err != nil || mt == "" {
		return []string{fmt.Sprintf("Response has no valid Content-Type (got %q); declared: %s",
			contentType, strings.Join(spec.SortedKeys(def.Content), ", "))}
	}
	mt = strings.ToLower(mt)
	_, media, ok := matchMediaType(mt, def.Content)
	if !ok {
		return []string{fmt.Sprintf("Content-Type %s is not declared for status %d (declared: %s)",
			mt, status, strings.Join(spec.SortedKeys(def.Content), ", "))}
	}
	if !isJSONMediaType(mt) || media == nil || media.Schema == nil {
		return nil
	}
	dec := json.NewDecoder(bytes.NewReader(body))
	dec.UseNumber()
	var v interface{}
	if err := dec.Decode(&v); err != nil {
		return []string{fmt.Sprintf("Response body is not valid JSON: %v", err)}
	}
	return ValidateValue(v, media.Schema, "$", 0)
}

func jsonEqual(a, b interface{}) bool {
	x, err1 := json.Marshal(a)
	y, err2 := json.Marshal(b)
	return err1 == nil && err2 == nil && bytes.Equal(x, y)
}

// ValidateValue checks a decoded JSON value (decoded with UseNumber) against a
// schema. It covers type, nullability, enum, required properties, nested
// properties and array items, allOf/oneOf/anyOf, string length and pattern,
// numeric bounds and the formats date-time, date and uuid.
func ValidateValue(v interface{}, s *spec.Schema, at string, depth int) []string {
	if s == nil || depth > maxSchemaDepth {
		return nil
	}
	var errs []string

	if v == nil {
		if s.Nullable || s.Type == "" || s.Type == "null" {
			return nil
		}
		return []string{fmt.Sprintf("%s: null is not allowed (type %s)", at, s.Type)}
	}

	for _, sub := range s.AllOf {
		errs = append(errs, ValidateValue(v, sub, at, depth+1)...)
	}
	for _, group := range []struct {
		name string
		subs []*spec.Schema
	}{{"oneOf", s.OneOf}, {"anyOf", s.AnyOf}} {
		if len(group.subs) == 0 {
			continue
		}
		matched := false
		for _, sub := range group.subs {
			if len(ValidateValue(v, sub, at, depth+1)) == 0 {
				matched = true
				break
			}
		}
		if !matched {
			errs = append(errs, fmt.Sprintf("%s: value matches none of the %s alternatives", at, group.name))
		}
	}

	if len(s.Enum) > 0 {
		found := false
		for _, e := range s.Enum {
			if jsonEqual(e, v) {
				found = true
				break
			}
		}
		if !found {
			errs = append(errs, fmt.Sprintf("%s: value is not one of the declared enum values", at))
		}
	}

	switch s.Type {
	case "object":
		obj, ok := v.(map[string]interface{})
		if !ok {
			return append(errs, fmt.Sprintf("%s: expected object, got %s", at, jsonKind(v)))
		}
		for _, r := range s.Required {
			if _, ok := obj[r]; !ok {
				errs = append(errs, fmt.Sprintf("%s: missing required property %q", at, r))
			}
		}
		for _, kv := range spec.Sorted(s.Properties) {
			if pv, ok := obj[kv.Key]; ok {
				errs = append(errs, ValidateValue(pv, kv.Value, at+"."+kv.Key, depth+1)...)
			}
		}
	case "array":
		arr, ok := v.([]interface{})
		if !ok {
			return append(errs, fmt.Sprintf("%s: expected array, got %s", at, jsonKind(v)))
		}
		for i, item := range arr {
			if i >= maxArrayItemsChecked {
				break
			}
			errs = append(errs, ValidateValue(item, s.Items, fmt.Sprintf("%s[%d]", at, i), depth+1)...)
		}
	case "string":
		str, ok := v.(string)
		if !ok {
			return append(errs, fmt.Sprintf("%s: expected string, got %s", at, jsonKind(v)))
		}
		n := uint64(len([]rune(str)))
		if n < s.MinLength {
			errs = append(errs, fmt.Sprintf("%s: string shorter than minLength %d", at, s.MinLength))
		}
		if s.MaxLength != nil && n > *s.MaxLength {
			errs = append(errs, fmt.Sprintf("%s: string longer than maxLength %d", at, *s.MaxLength))
		}
		if s.Pattern != "" {
			if re, err := regexp.Compile(s.Pattern); err == nil && !re.MatchString(str) {
				errs = append(errs, fmt.Sprintf("%s: string does not match pattern %q", at, s.Pattern))
			}
		}
		switch s.Format {
		case "date-time":
			if _, err := time.Parse(time.RFC3339, str); err != nil {
				errs = append(errs, fmt.Sprintf("%s: not an RFC 3339 date-time (%q)", at, str))
			}
		case "date":
			if _, err := time.Parse("2006-01-02", str); err != nil {
				errs = append(errs, fmt.Sprintf("%s: not a full-date (%q)", at, str))
			}
		case "uuid":
			if !uuidRegex.MatchString(str) {
				errs = append(errs, fmt.Sprintf("%s: not a UUID (%q)", at, str))
			}
		}
	case "integer", "number":
		num, ok := v.(json.Number)
		if !ok {
			return append(errs, fmt.Sprintf("%s: expected %s, got %s", at, s.Type, jsonKind(v)))
		}
		f, err := num.Float64()
		if err != nil {
			return append(errs, fmt.Sprintf("%s: invalid number %q", at, num.String()))
		}
		if s.Type == "integer" && f != float64(int64(f)) {
			errs = append(errs, fmt.Sprintf("%s: expected integer, got %s", at, num.String()))
		}
		if s.Min != nil && f < *s.Min {
			errs = append(errs, fmt.Sprintf("%s: %s is below minimum %v", at, num.String(), *s.Min))
		}
		if s.Max != nil && f > *s.Max {
			errs = append(errs, fmt.Sprintf("%s: %s is above maximum %v", at, num.String(), *s.Max))
		}
	case "boolean":
		if _, ok := v.(bool); !ok {
			errs = append(errs, fmt.Sprintf("%s: expected boolean, got %s", at, jsonKind(v)))
		}
	}
	return errs
}

func jsonKind(v interface{}) string {
	switch v.(type) {
	case map[string]interface{}:
		return "object"
	case []interface{}:
		return "array"
	case string:
		return "string"
	case json.Number:
		return "number"
	case bool:
		return "boolean"
	case nil:
		return "null"
	default:
		return fmt.Sprintf("%T", v)
	}
}

// requiresAuth reports whether an operation is protected, using its own
// security requirements if declared, else the document's global ones. A
// requirement list that contains an empty requirement ({}) makes auth optional.
func requiresAuth(op *spec.Operation, global []spec.SecurityRequirement) bool {
	reqs := global
	if op.SecurityDeclared {
		reqs = op.Security
	}
	if len(reqs) == 0 {
		return false
	}
	for _, r := range reqs {
		if len(r) == 0 {
			return false
		}
	}
	return true
}

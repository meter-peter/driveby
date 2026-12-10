package test

import (
	"strings"
	"testing"

	"github.com/meter-peter/driveby/driveby-cli/internal/spec"
	dbtesting "github.com/meter-peter/driveby/driveby-cli/internal/testing"
)

func productOp() *spec.Operation {
	product := &spec.Schema{
		Type:     "object",
		Required: []string{"id", "price", "created_at"},
		Properties: map[string]*spec.Schema{
			"id":         {Type: "string", Format: "uuid"},
			"price":      {Type: "number"},
			"created_at": {Type: "string", Format: "date-time"},
			"status":     {Type: "string", Enum: []interface{}{"active", "archived"}},
		},
	}
	return &spec.Operation{Responses: map[string]*spec.Response{
		"200": {Content: map[string]*spec.MediaType{"application/json": {Schema: product}}},
		"404": {Content: map[string]*spec.MediaType{"application/json": {Schema: &spec.Schema{Type: "object", Required: []string{"error"}}}}},
	}}
}

const okBody = `{"id":"f7cfc49d-824b-4728-a4c4-45e5901e3d42","price":19.99,"created_at":"2026-01-01T10:00:00Z","status":"active"}`

func TestConformanceAcceptsValidResponse(t *testing.T) {
	if v := dbtesting.CheckResponseConformance(productOp(), 200, "application/json; charset=utf-8", []byte(okBody)); len(v) != 0 {
		t.Fatalf("unexpected violations: %v", v)
	}
}

func TestConformanceDetectsViolations(t *testing.T) {
	cases := map[string]struct {
		ct, body, want string
	}{
		"wrong type":       {"application/json", `{"id":"f7cfc49d-824b-4728-a4c4-45e5901e3d42","price":"19.99","created_at":"2026-01-01T10:00:00Z"}`, "expected number"},
		"missing required": {"application/json", `{"id":"f7cfc49d-824b-4728-a4c4-45e5901e3d42","price":1}`, `missing required property "created_at"`},
		"date-time no tz":  {"application/json", `{"id":"f7cfc49d-824b-4728-a4c4-45e5901e3d42","price":1,"created_at":"2026-01-01T10:00:00"}`, "RFC 3339"},
		"enum":             {"application/json", `{"id":"f7cfc49d-824b-4728-a4c4-45e5901e3d42","price":1,"created_at":"2026-01-01T10:00:00Z","status":"gone"}`, "enum"},
		"content type":     {"text/plain", okBody, "Content-Type text/plain is not declared"},
	}
	for name, c := range cases {
		v := dbtesting.CheckResponseConformance(productOp(), 200, c.ct, []byte(c.body))
		if len(v) == 0 || !strings.Contains(strings.Join(v, "|"), c.want) {
			t.Errorf("%s: want violation containing %q, got %v", name, c.want, v)
		}
	}
	// error bodies are validated too
	if v := dbtesting.CheckResponseConformance(productOp(), 404, "application/json", []byte(`{"detail":{"error":"x"}}`)); len(v) == 0 {
		t.Error("404 body missing required 'error' was not reported")
	}
}

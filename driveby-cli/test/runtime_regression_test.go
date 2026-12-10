package test

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	dbtesting "github.com/meter-peter/driveby/driveby-cli/internal/testing"
	"github.com/meter-peter/driveby/driveby-cli/internal/types"
)

// Spec: one protected GET whose documented 200 body requires a date-time and
// which documents 404. Used by both regression tests below.
const regressionSpec = `{"openapi":"3.0.3","info":{"title":"t","version":"1.0.0"},
"components":{"securitySchemes":{"k":{"type":"apiKey","in":"header","name":"X-API-Key"}}},
"security":[{"k":[]}],
"paths":{"/items/{id}":{"get":{"operationId":"getItem","parameters":[{"name":"id","in":"path","required":true,"schema":{"type":"string"}}],
"responses":{"200":{"description":"ok","content":{"application/json":{"schema":{"type":"object","required":["t"],"properties":{"t":{"type":"string","format":"date-time"}}}}}},
"401":{"description":"unauth"},"404":{"description":"missing","content":{"application/json":{"schema":{"type":"object"}}}}}}}}}`

func writeSpec(t *testing.T) string {
	p := filepath.Join(t.TempDir(), "openapi.json")
	if err := os.WriteFile(p, []byte(regressionSpec), 0o644); err != nil {
		t.Fatal(err)
	}
	return p
}

// A documented 404 must count as a successful load-test request (vegeta marks
// every non-2xx result with an error string, which must not be used).
func TestP007CountsDocumented4xxAsSuccess(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(404)
		w.Write([]byte(`{}`))
	}))
	defer srv.Close()
	pt, err := dbtesting.NewPerformanceTester(types.ValidatorConfig{
		BaseURL: srv.URL, SpecPath: writeSpec(t), Timeout: 2 * time.Second,
		Auth: &types.AuthConfig{APIKey: "k"},
		PerformanceTarget: &types.PerformanceTargetConfig{MaxLatencyP95: time.Second, MinSuccessRate: 0.99, ConcurrentUsers: 20, Duration: time.Second},
	})
	if err != nil {
		t.Fatal(err)
	}
	rep, err := pt.TestPerformance(context.Background())
	if err != nil {
		t.Fatal(err)
	}
	b, _ := json.Marshal(rep)
	if !rep.Principles[0].Passed {
		t.Fatalf("documented 404 answers were counted as failures: %s", b)
	}
}

// An auth bypass must be reported even when the authenticated probe already
// failed for another reason (here: date-time without timezone).
func TestP006ReportsAuthBypassAlongsideOtherFindings(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		w.Write([]byte(`{"t":"2026-01-01T10:00:00"}`)) // 200 with or without a key
	}))
	defer srv.Close()
	ft := dbtesting.NewFunctionalTester(types.ValidatorConfig{
		BaseURL: srv.URL, SpecPath: writeSpec(t), Auth: &types.AuthConfig{APIKey: "k"},
	})
	rep, err := ft.TestEndpoints(context.Background())
	if err != nil {
		t.Fatal(err)
	}
	b, _ := json.Marshal(rep)
	if rep.Principles[0].Passed || !strings.Contains(string(b), "accepts an unauthenticated request") || !strings.Contains(string(b), "date-time") {
		t.Fatalf("expected both the date-time and the auth-bypass finding: %s", b)
	}
}

// DELETE must run after the other operations on the same path, so that a
// seeded resource is still present when GET exercises its success path.
func TestP006RunsDeleteLast(t *testing.T) {
	spec := strings.Replace(regressionSpec, `"get":{"operationId":"getItem"`, `"delete":{"operationId":"delItem","parameters":[{"name":"id","in":"path","required":true,"schema":{"type":"string"}}],"responses":{"204":{"description":"gone"},"401":{"description":"unauth"},"404":{"description":"missing"}}},"get":{"operationId":"getItem"`, 1)
	p := filepath.Join(t.TempDir(), "openapi.json")
	os.WriteFile(p, []byte(spec), 0o644)
	var order []string
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("X-API-Key") != "" {
			order = append(order, r.Method)
		}
		w.Header().Set("Content-Type", "application/json")
		if r.Method == "DELETE" {
			w.WriteHeader(204)
			return
		}
		w.Write([]byte(`{"t":"2026-01-01T10:00:00Z"}`))
	}))
	defer srv.Close()
	ft := dbtesting.NewFunctionalTester(types.ValidatorConfig{BaseURL: srv.URL, SpecPath: p, Auth: &types.AuthConfig{APIKey: "k"}})
	if _, err := ft.TestEndpoints(context.Background()); err != nil {
		t.Fatal(err)
	}
	if len(order) < 2 || order[0] != "GET" || order[len(order)-1] != "DELETE" {
		t.Fatalf("authenticated request order %v, want GET before DELETE", order)
	}
}

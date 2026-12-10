package test

import (
	"context"
	"encoding/json"
	"testing"

	"github.com/meter-peter/driveby/driveby-cli/internal/principles"
	"github.com/meter-peter/driveby/driveby-cli/internal/types"
)

// Regression test for the P003 aggregation defect found in the 2026-12
// revision: per-operation checks were overwritten inside a map-ordered loop, so
// the check (and P003) reflected whichever operation was visited last.
func TestP003FourxxCheckIsConjunctionOverOperations(t *testing.T) {
	l := loadTestDoc(t, "testdata/mixed-4xx-api.json")
	checker := &principles.P003Errors{}
	for i := 0; i < 50; i++ {
		result := checker.Check(context.Background(), l.GetDocument(), types.ValidationModeStrict)
		details, _ := result.Details.(map[string]interface{})
		checks, _ := details["checks"].(map[string]bool)
		if checks == nil {
			t.Fatalf("no checks map in P003 details: %#v", result.Details)
		}
		if checks["All operations document 4xx error responses"] {
			t.Fatalf("run %d: 4xx check passed although GET /r17 documents no 4xx response", i)
		}
	}
}

// Axiom 2: the same document and mode must yield byte-identical results.
func TestStaticPrinciplesAreDeterministic(t *testing.T) {
	for _, file := range []string{"testdata/mixed-4xx-api.json", "testdata/real-world-petstore.json", "testdata/missing-errors-api.json"} {
		l := loadTestDoc(t, file)
		checkers := []principles.PrincipleChecker{
			&principles.P001Compliance{}, &principles.P002Documentation{}, &principles.P003Errors{},
			&principles.P004Schema{}, &principles.P005Security{}, &principles.P008Versioning{},
		}
		for _, c := range checkers {
			var first string
			for i := 0; i < 30; i++ {
				r := c.Check(context.Background(), l.GetDocument(), types.ValidationModeStrict)
				b, err := json.Marshal(r)
				if err != nil {
					t.Fatal(err)
				}
				if i == 0 {
					first = string(b)
				} else if string(b) != first {
					t.Fatalf("%s on %s: result differs between runs 0 and %d", r.Principle.ID, file, i)
				}
			}
		}
	}
}

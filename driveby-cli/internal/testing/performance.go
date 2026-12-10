package testing

import (
	"context"
	"encoding/base64"
	"fmt"
	"io"
	"net/http"
	"strings"
	"sync"
	"time"

	"github.com/meter-peter/driveby/driveby-cli/internal/loader"
	"github.com/meter-peter/driveby/driveby-cli/internal/spec"
	"github.com/meter-peter/driveby/driveby-cli/internal/types"
	"github.com/sirupsen/logrus"
	vegeta "github.com/tsenart/vegeta/v12/lib"
)

func basicAuth(username, password string) string {
	return base64.StdEncoding.EncodeToString([]byte(username + ":" + password))
}

// PerformanceTester handles performance testing of API endpoints
type PerformanceTester struct {
	config  types.ValidatorConfig
	loader  *loader.Loader
	metrics *vegeta.Metrics
	mu      sync.Mutex // Protect metrics access
}

// NewPerformanceTester creates a new performance tester instance
func NewPerformanceTester(config types.ValidatorConfig) (*PerformanceTester, error) {
	if err := types.ValidateConfig(config); err != nil {
		return nil, fmt.Errorf("invalid validator config: %w", err)
	}
	return &PerformanceTester{
		config:  config,
		loader:  loader.NewLoader(),
		metrics: &vegeta.Metrics{},
	}, nil
}

// cleanup releases any resources held by the tester
func (t *PerformanceTester) cleanup() {
	t.mu.Lock()
	defer t.mu.Unlock()

	if t.metrics != nil {
		t.metrics.Close()
		t.metrics = nil
	}
	if t.loader != nil {
		t.loader = nil
	}
}

// TestPerformance runs performance tests against all endpoints
func (t *PerformanceTester) TestPerformance(ctx context.Context) (*types.ValidationReport, error) {
	defer t.cleanup()

	// Load OpenAPI spec
	if err := t.loader.LoadFromFileOrURL(t.config.SpecPath); err != nil {
		return nil, fmt.Errorf("failed to load API spec: %w", err)
	}
	doc := t.loader.GetDocument()
	if doc == nil {
		return nil, fmt.Errorf("failed to get API document")
	}

	// Build auth header if configured
	var authHeader http.Header
	if t.config.Auth != nil {
		authHeader = make(http.Header)
		if t.config.Auth.APIKey != "" {
			header := t.config.Auth.APIKeyHeader
			if header == "" {
				header = "X-API-Key"
			}
			authHeader.Set(header, t.config.Auth.APIKey)
		} else if t.config.Auth.Token != "" {
			tokenType := t.config.Auth.TokenType
			if tokenType == "" {
				tokenType = "Bearer"
			}
			header := t.config.Auth.TokenHeader
			if header == "" {
				header = "Authorization"
			}
			authHeader.Set(header, fmt.Sprintf("%s %s", tokenType, t.config.Auth.Token))
		} else if t.config.Auth.Username != "" {
			authHeader.Set("Authorization", "Basic "+basicAuth(t.config.Auth.Username, t.config.Auth.Password))
		}
	}

	// Create targets for all endpoints
	var targets []vegeta.Target
	targetOps := map[string]*spec.Operation{}
	for _, kv := range spec.Sorted(doc.Paths()) {
		path, pathItem := kv.Key, kv.Value
		if pathItem == nil || pathItem.Operations == nil {
			continue
		}
		for _, method := range spec.SortedKeys(pathItem.Operations) {
			// Skip endpoints that are not suitable for load testing
			if method == "DELETE" || method == "PATCH" {
				continue
			}
			op := pathItem.Operations[method]
			if op == nil || op.Deprecated {
				continue
			}
			// Same request derivation as P006: path parameters and bodies
			// come from declared examples or fixed per-type values.
			url := fmt.Sprintf("%s%s", t.config.BaseURL, SubstitutePathParams(path, op))
			header := http.Header{}
			for k, v := range authHeader {
				header[k] = v
			}
			header.Set("Accept", "application/json")
			target := vegeta.Target{Method: method, URL: url, Header: header}
			if rb, err := BuildRequestBody(op); err == nil && rb != nil {
				if b, err := io.ReadAll(rb); err == nil {
					target.Body = b
					header.Set("Content-Type", "application/json")
				}
			}
			targets = append(targets, target)
			targetOps[method+" "+url] = op
		}
	}

	if len(targets) == 0 {
		return nil, fmt.Errorf("no suitable endpoints found for load testing")
	}

	// Configure the attack
	rate := vegeta.Rate{
		Freq: t.config.PerformanceTarget.ConcurrentUsers,
		Per:  time.Second,
	}
	duration := t.config.PerformanceTarget.Duration
	if duration == 0 {
		duration = 5 * time.Minute // Default duration
	}

	timeout := t.config.Timeout
	if timeout == 0 {
		timeout = 5 * time.Second
	}
	attacker := vegeta.NewAttacker(
		vegeta.Timeout(timeout),
		vegeta.KeepAlive(false),
		vegeta.Connections(t.config.PerformanceTarget.ConcurrentUsers),
	)
	targeter := vegeta.NewStaticTargeter(targets...)

	logrus.Infof("[loadtest] Starting: %d req/s for %s against %d targets", rate.Freq, duration, len(targets))

	// Run the attack with context-based cancellation
	var okCount uint64
	done := make(chan struct{})
	go func() {
		defer close(done)
		for res := range attacker.Attack(targeter, rate, duration, "DriveBy Load Test") {
			t.mu.Lock()
			t.metrics.Add(res)
			// A request succeeds if it received a response (Code > 0; transport
			// errors have Code 0) with a status code documented for its
			// operation, other than 5xx. res.Error is not used: vegeta also sets
			// it for every non-2xx status, including documented 4xx answers.
			// (vegeta's Metrics.Errors is a de-duplicated list of messages and
			// must not be used as a count either.)
			if res.Code > 0 && res.Code < 500 {
				if op, ok := targetOps[res.Method+" "+res.URL]; ok {
					if _, documented := lookupResponse(op, int(res.Code)); documented {
						okCount++
					}
				}
			}
			t.mu.Unlock()
		}
	}()

	// Wait for completion or hard deadline (duration + 15s)
	select {
	case <-done:
		logrus.Info("[loadtest] Attack completed normally")
	case <-time.After(duration + 15*time.Second):
		logrus.Warn("[loadtest] Hard deadline reached, stopping attack")
		attacker.Stop()
		<-done
	case <-ctx.Done():
		attacker.Stop()
		<-done
	}

	t.mu.Lock()
	t.metrics.Close()
	metrics := t.metrics
	t.metrics = nil // Prevent double close
	t.mu.Unlock()

	successRate := 0.0
	if metrics.Requests > 0 {
		successRate = float64(okCount) / float64(metrics.Requests)
	}
	errorRate := 1 - successRate

	// Create performance report
	report := &types.ValidationReport{
		Version:     t.config.Version,
		Environment: t.config.Environment,
		Timestamp:   time.Now(),
		Principles: []types.PrincipleResult{
			{
				Principle: types.CorePrinciples[6], // P007: API Performance Compliance
				Passed:    true,
				Details: &types.PerformanceMetrics{
					StartTime:      time.Now().Add(-duration),
					EndTime:        time.Now(),
					TotalRequests:  metrics.Requests,
					SuccessCount:   okCount,
					ErrorCount:     metrics.Requests - okCount,
					ErrorRate:      errorRate,
					LatencyP50:     metrics.Latencies.P50,
					LatencyP95:     metrics.Latencies.P95,
					LatencyP99:     metrics.Latencies.P99,
					RequestsPerSec: metrics.Rate,
				},
			},
		},
	}

	// Check against performance targets
	var failedChecks []string
	if t.config.PerformanceTarget.MaxLatencyP95 > 0 && metrics.Latencies.P95 > t.config.PerformanceTarget.MaxLatencyP95 {
		failedChecks = append(failedChecks, fmt.Sprintf("P95 latency (%s) exceeded target (%s)",
			metrics.Latencies.P95, t.config.PerformanceTarget.MaxLatencyP95))
	}

	if t.config.PerformanceTarget.MinSuccessRate > 0 && successRate < t.config.PerformanceTarget.MinSuccessRate {
		failedChecks = append(failedChecks, fmt.Sprintf("Success rate (%.2f%%) below target (%.2f%%)",
			successRate*100, t.config.PerformanceTarget.MinSuccessRate*100))
	}

	if len(failedChecks) > 0 {
		report.Principles[0].Passed = false
		report.Principles[0].Message = strings.Join(failedChecks, "; ")
	} else {
		report.Principles[0].Message = "All performance targets met"
	}

	report.TotalChecks = 1
	if report.Principles[0].Passed {
		report.PassedChecks = 1
	} else {
		report.FailedChecks = 1
	}

	return report, nil
}

// runPerformanceTests executes a load test against the specified targets
func (t *PerformanceTester) runPerformanceTests(targets []vegeta.Target) (*types.PerformanceTestResult, error) {
	attacker := vegeta.NewAttacker()
	targeter := vegeta.NewStaticTargeter(targets...)
	pacer := vegeta.Rate{Freq: 50, Per: time.Second} // 50 requests per second
	duration := 10 * time.Second
	metrics := &vegeta.Metrics{}

	for res := range attacker.Attack(targeter, pacer, duration, "Performance Test") {
		metrics.Add(res)
	}
	metrics.Close()

	perfMetrics := &types.PerformanceMetrics{
		StartTime:      time.Now().Add(-duration),
		EndTime:        time.Now(),
		TotalRequests:  metrics.Requests,
		SuccessCount:   uint64(float64(metrics.Requests) * metrics.Success),
		ErrorCount:     uint64(float64(metrics.Requests) * (1 - metrics.Success)),
		ErrorRate:      1 - metrics.Success,
		LatencyP50:     metrics.Latencies.P50,
		LatencyP95:     metrics.Latencies.P95,
		LatencyP99:     metrics.Latencies.P99,
		RequestsPerSec: float64(metrics.Requests) / duration.Seconds(),
	}

	return &types.PerformanceTestResult{Performance: perfMetrics}, nil
}

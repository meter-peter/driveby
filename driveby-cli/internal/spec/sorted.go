package spec

import "sort"

// KV is a key/value pair produced by Sorted.
type KV[V any] struct {
	Key   string
	Value V
}

// Sorted returns the entries of m ordered by key. Go map iteration order is
// randomised, so every loop whose result reaches a verdict or a report must
// iterate in a fixed order (Axiom 2, Determinism).
func Sorted[V any](m map[string]V) []KV[V] {
	out := make([]KV[V], 0, len(m))
	for k, v := range m {
		out = append(out, KV[V]{Key: k, Value: v})
	}
	sort.Slice(out, func(i, j int) bool { return out[i].Key < out[j].Key })
	return out
}

// SortedKeys returns the keys of m in ascending order.
func SortedKeys[V any](m map[string]V) []string {
	out := make([]string, 0, len(m))
	for k := range m {
		out = append(out, k)
	}
	sort.Strings(out)
	return out
}

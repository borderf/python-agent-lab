// Package reconcile compares two daily snapshots of paid orders.
package reconcile

import (
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"sort"
	"strings"
)

type Entry struct {
	ID    string `json:"id"`
	Cents *int64 `json:"cents"`
}

type Batch struct {
	Orders      []Entry `json:"orders"`
	Settlements []Entry `json:"settlements"`
}

type Difference struct {
	ID   string `json:"id"`
	Kind string `json:"kind"`
}

// Decode reads one complete batch. Both sides may be empty arrays.
func Decode(r io.Reader) (Batch, error) {
	var batch Batch
	decoder := json.NewDecoder(r)
	decoder.DisallowUnknownFields()
	if err := decoder.Decode(&batch); err != nil {
		return Batch{}, fmt.Errorf("read batch: %w", err)
	}
	switch err := decoder.Decode(new(json.RawMessage)); err {
	case io.EOF:
	case nil:
		return Batch{}, errors.New("expected exactly one JSON value")
	default:
		return Batch{}, fmt.Errorf("after batch: %w", err)
	}
	if batch.Orders == nil || batch.Settlements == nil {
		return Batch{}, errors.New("orders and settlements must be arrays")
	}
	return batch, nil
}

func index(entries []Entry) (map[string]int64, error) {
	amounts := make(map[string]int64, len(entries))
	for _, entry := range entries {
		id := strings.TrimSpace(entry.ID)
		if id == "" || entry.Cents == nil || *entry.Cents < 0 {
			return nil, errors.New("each entry needs an id and non-negative cents")
		}
		if previous, exists := amounts[id]; exists && previous != *entry.Cents {
			return nil, fmt.Errorf("conflicting entries for %q", id)
		}
		amounts[id] = *entry.Cents
	}
	return amounts, nil
}

func Compare(batch Batch) ([]Difference, error) {
	orders, err := index(batch.Orders)
	if err != nil {
		return nil, fmt.Errorf("orders: %w", err)
	}
	settlements, err := index(batch.Settlements)
	if err != nil {
		return nil, fmt.Errorf("settlements: %w", err)
	}
	diffs := make([]Difference, 0)
	for id, expected := range orders {
		actual, exists := settlements[id]
		switch {
		case !exists:
			diffs = append(diffs, Difference{id, "missing"})
		case actual != expected:
			diffs = append(diffs, Difference{id, "amount"})
		}
	}
	for id := range settlements {
		if _, exists := orders[id]; !exists {
			diffs = append(diffs, Difference{id, "unexpected"})
		}
	}
	sort.Slice(diffs, func(i, j int) bool { return diffs[i].ID < diffs[j].ID })
	return diffs, nil
}

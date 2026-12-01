package reconcile

import (
	"context"
	"errors"
	"net/http/httptest"
	"os"
	"reflect"
	"strings"
	"testing"
)

func TestDay(t *testing.T) {
	f, err := os.Open("testdata/day.json")
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	batch, err := Decode(f)
	if err != nil {
		t.Fatal(err)
	}
	got, err := Compare(batch)
	want := []Difference{{"10003", "missing"}, {"10030", "unexpected"}, {"trial", "missing"}}
	if err != nil || !reflect.DeepEqual(got, want) {
		t.Fatalf("got %v, %v", got, err)
	}
}

func TestCases(t *testing.T) {
	zero, one := int64(0), int64(1)
	for _, tc := range []struct {
		name  string
		batch Batch
		want  []Difference
		bad   bool
	}{
		{"empty", Batch{}, []Difference{}, false},
		{"replay", Batch{[]Entry{{" A", &zero}, {"A", &zero}}, []Entry{{"A", &zero}}}, []Difference{}, false},
		{"amount", Batch{[]Entry{{"A", &zero}}, []Entry{{"A", &one}}}, []Difference{{"A", "amount"}}, false},
		{"conflict", Batch{Settlements: []Entry{{"A", &zero}, {"A", &one}}}, nil, true},
	} {
		t.Run(tc.name, func(t *testing.T) {
			got, err := Compare(tc.batch)
			if (err != nil) != tc.bad || !reflect.DeepEqual(got, tc.want) {
				t.Fatalf("got %v, %v", got, err)
			}
		})
	}
}

// A deterministic cancellation experiment. No timer or network is needed.
func TestCancelBlockedSend(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	jobs := make(chan string)
	exited := make(chan error)
	go func() {
		select {
		case jobs <- "day.json":
			exited <- nil
		case <-ctx.Done():
			exited <- ctx.Err()
		}
	}()
	cancel()
	if err := <-exited; !errors.Is(err, context.Canceled) {
		t.Fatalf("got %v", err)
	}
}

func TestHTTP(t *testing.T) {
	for _, tc := range []struct {
		name, body string
		status     int
	}{
		{"empty", `{"orders":[],"settlements":[]}`, 200},
		{"missing", `{"orders":[]}`, 400},
		{"extra", `{"orders":[],"settlements":[],"x":0}`, 400},
		{"trailing", `{"orders":[],"settlements":[]} {}`, 400},
		{"bad amount", `{"orders":[{"id":"a","cents":true}],"settlements":[]}`, 400},
		{"absent cents", `{"orders":[{"id":"a"}],"settlements":[]}`, 422},
		{"negative", `{"orders":[{"id":"a","cents":-1}],"settlements":[]}`, 422},
	} {
		t.Run(tc.name, func(t *testing.T) {
			w := httptest.NewRecorder()
			Handler(w, httptest.NewRequest("POST", "/reconcile", strings.NewReader(tc.body)))
			if w.Code != tc.status {
				t.Fatalf("got %d: %s", w.Code, w.Body.String())
			}
			if w.Code == 200 && w.Body.String() != "[]\n" {
				t.Fatalf("got %s", w.Body.String())
			}
		})
	}
}

func BenchmarkCompare(b *testing.B) {
	amount := int64(19900)
	batch := Batch{[]Entry{{"A", &amount}}, []Entry{{"A", &amount}}}
	b.ReportAllocs()
	for i := 0; i < b.N; i++ {
		if _, err := Compare(batch); err != nil {
			b.Fatal(err)
		}
	}
}

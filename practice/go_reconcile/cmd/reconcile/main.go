package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"os"
	"time"

	"example.org/python-agent-lab/reconcile"
)

func run(args []string) error {
	if len(args) != 1 {
		return errors.New("usage: reconcile FILE | serve")
	}
	if args[0] == "serve" {
		server := &http.Server{Addr: "127.0.0.1:8766", Handler: http.HandlerFunc(reconcile.Handler),
			ReadTimeout: 5 * time.Second, WriteTimeout: 5 * time.Second}
		fmt.Fprintln(os.Stderr, "POST http://127.0.0.1:8766/reconcile")
		return server.ListenAndServe()
	}
	file, err := os.Open(args[0])
	if err != nil {
		return err
	}
	defer file.Close()
	batch, err := reconcile.Decode(file)
	if err != nil {
		return err
	}
	diffs, err := reconcile.Compare(batch)
	if err != nil {
		return err
	}
	return json.NewEncoder(os.Stdout).Encode(diffs)
}

func main() {
	if err := run(os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

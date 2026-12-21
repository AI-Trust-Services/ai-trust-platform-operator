#!/usr/bin/env python3
# Static analysis linter for Go Kubernetes operator reconcile functions.
# Detects common anti-patterns via regex heuristics.
#
# Usage:
#   python3 reconcile_lint.py --controller <file_or_directory> [--format text|json]

import sys
import os
import re
import json
import argparse

PATTERNS = [
    ("time_sleep",       "FAIL", r'time\.Sleep\(',
     "time.Sleep inside reconcile blocks the work queue. Use `ctrl.Result{RequeueAfter: ...}`"),
    ("spec_update",      "FAIL", r'r\.Client\.Update\((?!.*[Ss]tatus)',
     "r.Client.Update() mutates spec — use r.Status().Update() for status changes"),
    ("http_no_context",  "WARN", r'http\.Get\(|http\.Post\(',
     "http call without context — pass ctx to avoid goroutine leaks on cancellation"),
    ("fatal_ops",        "FAIL", r'os\.Exit\(|log\.Fatal\(|panic\(',
     "Fatal/panic in reconcile crashes the controller — return an error instead"),
    ("missing_finalizer","WARN", r'DeletionTimestamp',
     "DeletionTimestamp check found but no finalizer add/remove detected — verify finalizer lifecycle"),
]

MAX_RECONCILE_LINES = 80


def lint_file(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()

    if "func (r *" not in text or "Reconcile(" not in text:
        return []

    findings = []

    # Extract reconcile function body (heuristic: from "func.*Reconcile(" to next top-level "func ")
    reconcile_match = re.search(r'func \([^)]+\) Reconcile\(.*?\{', text, re.DOTALL)
    if reconcile_match:
        start = reconcile_match.end()
        rest = text[start:]
        # find matching closing brace (rough heuristic)
        depth = 1
        end = 0
        for i, ch in enumerate(rest):
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    end = i
                    break
        body = rest[:end]
        line_count = body.count('\n')
        if line_count > MAX_RECONCILE_LINES:
            findings.append({
                "check": "oversized_reconcile",
                "severity": "WARN",
                "message": f"Reconcile function is {line_count} lines (>{MAX_RECONCILE_LINES}). Consider splitting into sub-reconcilers."
            })
    else:
        body = text

    for key, severity, pattern, message in PATTERNS:
        if re.search(pattern, body):
            # special case: missing_finalizer — only warn if no finalizer handling found
            if key == "missing_finalizer":
                if not re.search(r'AddFinalizer|RemoveFinalizer|controllerutil\.Contains', body):
                    findings.append({"check": key, "severity": severity, "message": message})
            else:
                findings.append({"check": key, "severity": severity, "message": message})

    return findings


def collect_go_files(path):
    if os.path.isfile(path):
        return [path]
    files = []
    for root, _, names in os.walk(path):
        for n in names:
            if n.endswith(".go"):
                files.append(os.path.join(root, n))
    return sorted(files)


def main():
    parser = argparse.ArgumentParser(description="Lint Go Kubernetes reconcile functions.")
    parser.add_argument("--controller", required=True, help="Go file or directory")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()

    if not os.path.exists(args.controller):
        print(f"ERROR: path not found: {args.controller}", file=sys.stderr)
        sys.exit(2)

    files = collect_go_files(args.controller)
    all_results = {}
    any_fail = False

    for f in files:
        findings = lint_file(f)
        if findings:
            all_results[f] = findings
            if any(r["severity"] == "FAIL" for r in findings):
                any_fail = True

    if args.format == "json":
        print(json.dumps(all_results, indent=2))
    else:
        if not all_results:
            print("No issues found.")
        for f, findings in all_results.items():
            print(f"\n=== {f} ===")
            for r in findings:
                print(f"  [{r['severity']}] {r['message']}")

    sys.exit(1 if any_fail else 0)


if __name__ == "__main__":
    main()

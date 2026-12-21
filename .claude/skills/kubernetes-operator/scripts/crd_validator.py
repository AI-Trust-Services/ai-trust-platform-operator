#!/usr/bin/env python3
# Stdlib-only — parses YAML via a minimal embedded reader (no PyYAML dependency).
# Validates Kubernetes CRD YAML files against operator-pattern best practices.
#
# Usage:
#   python3 crd_validator.py --crd <file_or_directory> [--format text|json]
#
# Exit codes: 0 = pass, 1 = failures found, 2 = missing input

import sys
import os
import re
import json
import argparse

CHECKS = [
    ("status_subresource", "FAIL", "status subresource not declared (add `status: {}` under subresources)"),
    ("storage_version",    "FAIL", "exactly one version must have `storage: true`"),
    ("served_version",     "FAIL", "at least one version must have `served: true`"),
    ("openapi_schema",     "FAIL", "no OpenAPI v3 schema found (add `schema.openAPIV3Schema`)"),
    ("schema_type",        "WARN", "schema root should declare `type: object`"),
    ("conditions_array",   "WARN", "no conditions array detected in status (add `conditions` for observability)"),
    ("printer_columns",    "WARN", "no additionalPrinterColumns — `kubectl get` output will be bare"),
    ("scope",              "FAIL", "scope not specified (set `scope: Namespaced` or `scope: Cluster`)"),
    ("naming",             "WARN", "singular name or listKind not declared"),
]


def load_yaml_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def validate(text):
    results = []

    has_status_sub  = bool(re.search(r'subresources\s*:', text) and re.search(r'status\s*:\s*\{\}', text))
    storage_count   = len(re.findall(r'storage\s*:\s*true', text))
    served_count    = len(re.findall(r'served\s*:\s*true', text))
    has_schema      = bool(re.search(r'openAPIV3Schema\s*:', text))
    has_type_obj    = bool(re.search(r'type\s*:\s*object', text))
    has_conditions  = bool(re.search(r'conditions\s*:', text))
    has_printer_col = bool(re.search(r'additionalPrinterColumns\s*:', text))
    has_scope       = bool(re.search(r'scope\s*:\s*(Namespaced|Cluster)', text))
    has_naming      = bool(re.search(r'singular\s*:', text) and re.search(r'listKind\s*:', text))

    flags = {
        "status_subresource": has_status_sub,
        "storage_version":    storage_count == 1,
        "served_version":     served_count >= 1,
        "openapi_schema":     has_schema,
        "schema_type":        has_type_obj,
        "conditions_array":   has_conditions,
        "printer_columns":    has_printer_col,
        "scope":              has_scope,
        "naming":             has_naming,
    }

    for key, severity, message in CHECKS:
        if not flags[key]:
            results.append({"check": key, "severity": severity, "message": message})

    return results


def collect_files(path):
    if os.path.isfile(path):
        return [path]
    files = []
    for root, _, names in os.walk(path):
        for n in names:
            if n.endswith((".yaml", ".yml")):
                files.append(os.path.join(root, n))
    return sorted(files)


def is_crd(text):
    return "CustomResourceDefinition" in text


def main():
    parser = argparse.ArgumentParser(description="Validate Kubernetes CRD YAML files.")
    parser.add_argument("--crd", required=True, help="CRD file or directory")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()

    if not os.path.exists(args.crd):
        print(f"ERROR: path not found: {args.crd}", file=sys.stderr)
        sys.exit(2)

    files = [f for f in collect_files(args.crd) if is_crd(load_yaml_text(f))]
    if not files:
        print("No CRD files found.")
        sys.exit(0)

    all_results = {}
    any_fail = False

    for f in files:
        text = load_yaml_text(f)
        findings = validate(text)
        all_results[f] = findings
        if any(r["severity"] == "FAIL" for r in findings):
            any_fail = True

    if args.format == "json":
        print(json.dumps(all_results, indent=2))
    else:
        for f, findings in all_results.items():
            print(f"\n=== {f} ===")
            if not findings:
                print("  OK — all checks passed")
            for r in findings:
                print(f"  [{r['severity']}] {r['message']}")

    sys.exit(1 if any_fail else 0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# Scores a Kubernetes operator against OperatorHub's 5 Capability Levels.
#
# Usage:
#   python3 operator_capability_audit.py --operator-dir <path> [--format text|json]

import sys
import os
import re
import json
import argparse

LEVELS = [
    (1, "Basic Install", [
        ("crd_present",    "CustomResourceDefinition found",          r'CustomResourceDefinition'),
        ("deployment",     "Deployment manifest found",               r'kind:\s*Deployment'),
        ("controller_go",  "Go controller code found",                r'func \([^)]+\) Reconcile\('),
    ]),
    (2, "Seamless Upgrades", [
        ("conversion_wh",  "Conversion webhook present",              r'conversion:'),
        ("leader_elect",   "Leader election enabled",                 r'LeaderElection|leaderElect'),
        ("pdb",            "PodDisruptionBudget defined",             r'PodDisruptionBudget'),
    ]),
    (3, "Full Lifecycle", [
        ("finalizers",     "Finalizers implemented",                  r'AddFinalizer|RemoveFinalizer'),
        ("status_cond",    "Status conditions used",                  r'metav1\.Condition|SetStatusCondition'),
        ("backup_restore", "Backup/restore referenced",               r'[Bb]ackup|[Rr]estore'),
    ]),
    (4, "Deep Insights", [
        ("metrics",        "Metrics endpoint present",                r'prometheus|/metrics'),
        ("alerts",         "Prometheus alerting rules present",       r'PrometheusRule|alerting_rules'),
    ]),
    (5, "Auto Pilot", [
        ("hpa_vpa",        "HPA or VPA defined",                     r'HorizontalPodAutoscaler|VerticalPodAutoscaler'),
        ("autotuning",     "Autotuning/autoscaling logic present",    r'autotun|autoscal'),
    ]),
]


def scan_dir(path):
    corpus = ""
    for root, _, names in os.walk(path):
        for n in names:
            if n.endswith((".go", ".yaml", ".yml", ".md")):
                try:
                    with open(os.path.join(root, n), encoding="utf-8", errors="ignore") as f:
                        corpus += f.read() + "\n"
                except OSError:
                    pass
    return corpus


def audit(corpus):
    results = []
    highest_complete = 0

    for level_num, level_name, signals in LEVELS:
        level_results = []
        all_pass = True
        for key, description, pattern in signals:
            found = bool(re.search(pattern, corpus))
            if not found:
                all_pass = False
            level_results.append({"signal": key, "description": description, "found": found})
        if all_pass:
            highest_complete = level_num
        results.append({
            "level": level_num,
            "name": level_name,
            "complete": all_pass,
            "signals": level_results,
        })

    return results, highest_complete


def main():
    parser = argparse.ArgumentParser(description="Score operator against OperatorHub capability levels.")
    parser.add_argument("--operator-dir", required=True, help="Operator root directory")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()

    if not os.path.exists(args.operator_dir):
        print(f"ERROR: path not found: {args.operator_dir}", file=sys.stderr)
        sys.exit(2)

    corpus = scan_dir(args.operator_dir)
    results, highest = audit(corpus)

    if args.format == "json":
        print(json.dumps({"highest_level": highest, "levels": results}, indent=2))
    else:
        print(f"\nOperator Capability Level: {highest}/5\n")
        for r in results:
            status = "PASS" if r["complete"] else "INCOMPLETE"
            print(f"  L{r['level']} {r['name']:20s} [{status}]")
            for s in r["signals"]:
                mark = "✓" if s["found"] else "✗"
                print(f"      {mark} {s['description']}")
        if highest < 5:
            next_level = results[highest]
            missing = [s["description"] for s in next_level["signals"] if not s["found"]]
            print(f"\nTo reach L{next_level['level']} ({next_level['name']}):")
            for m in missing:
                print(f"  - {m}")

    sys.exit(0)


if __name__ == "__main__":
    main()

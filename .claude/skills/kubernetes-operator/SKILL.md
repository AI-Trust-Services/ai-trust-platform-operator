# Kubernetes Operator Skill

> Slash command: `/operator-audit`
> Version: 2.9.0 | License: MIT

## Purpose

Most operator bugs are not Kubernetes bugs — they are reconcile-loop bugs. This skill catches them before deployment.

Use this skill when:
- Building a new operator or auditing an existing one
- Designing or reviewing CRD APIs
- Choosing an operator framework
- Hardening RBAC and validation
- Reviewing reconcile logic for anti-patterns

Do NOT use for plain Helm packaging, standard kubectl deployments, or general Kubernetes security reviews.

---

## Core Principle

**An operator is a reconcile loop, not a script.**

```
observe actual state
    ↓
compare to desired spec
    ↓
act (idempotently)
    ↓
update status
    ↓
requeue if needed
```

---

## Three Validation Tools

### 1. CRD Validator (`scripts/crd_validator.py`)

Validates CRD YAML against best practices:
- Status subresource declared
- Exactly one storage version
- At least one served version
- OpenAPI v3 schema present with proper typing
- Conditions array support
- Printer columns configured
- Scope specified
- Singular name and listKind declared

```bash
python3 .claude/skills/kubernetes-operator/scripts/crd_validator.py --crd crds/ --format text
```

### 2. Reconcile Linter (`scripts/reconcile_lint.py`)

Flags anti-patterns in Go controller code:
- `time.Sleep()` blocking the work queue
- `r.Client.Update()` on spec instead of status
- Missing context in HTTP calls
- Fatal operations (`os.Exit`, `log.Fatal`, `panic`)
- Unbalanced finalizer handling
- Oversized reconcile functions (>80 lines)

```bash
python3 .claude/skills/kubernetes-operator/scripts/reconcile_lint.py --controller operator/ --format text
```

### 3. Operator Capability Auditor (`scripts/operator_capability_audit.py`)

Scores against OperatorHub's 5 Capability Levels:
- **L1** Basic Install — CRD + Deployment + controller
- **L2** Seamless Upgrades — conversion webhooks, leader election, PDB
- **L3** Full Lifecycle — finalizers, status conditions, backup/restore
- **L4** Deep Insights — metrics, Prometheus alerting rules
- **L5** Auto Pilot — HPA/VPA, autotuning logic

Target: reach **L3 before public release**.

```bash
python3 .claude/skills/kubernetes-operator/scripts/operator_capability_audit.py --operator-dir operator/ --format text
```

---

## `/operator-audit` Command

Run a full audit of this operator:

1. Validate all CRDs in `crds/`
2. Lint reconcile functions in `operator/`
3. Score capability level
4. Report findings with remediation guidance

---

## Framework Decision Matrix

| Language | Simple | Production |
|----------|--------|-----------|
| Go | kubebuilder | controller-runtime |
| Python | KOPF | KOPF |
| Java | java-operator-sdk | java-operator-sdk |
| Any | metacontroller | — |

This project uses **controller-runtime** (Go) — correct choice for production-grade multi-tenant operator.

---

## References

- [Operator Pattern](references/operator_pattern.md)
- [CRD Design](references/crd_design.md)
- [Reconcile Loop](references/reconcile_loop.md)
- [Tooling Landscape](references/tooling_landscape.md)

## Assets

- [CRD Template](assets/crd_template.yaml) — production-ready CRD passing crd_validator.py
- [Reconcile Skeleton](assets/reconcile_skeleton.go) — controller-runtime skeleton with finalizers + status conditions

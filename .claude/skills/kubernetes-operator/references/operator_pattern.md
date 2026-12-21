# Operator Pattern Reference

An operator is a Kubernetes controller that encodes operational knowledge — installation, upgrades, failover — that would otherwise live only in runbooks.

## When to build one

Build an operator when the application has:
- Complex lifecycle operations beyond a simple deployment
- Statefulness requiring leader election or peer discovery
- Multiple teams needing API-based provisioning
- Unevenly-applied operational procedures

**A Helm chart is enough for most stateless apps** — start simple.

## Spec vs Status split

| Field | Owner | Purpose |
|-------|-------|---------|
| `spec` | User | Intent — what the user wants |
| `status` | Controller | Reality — what the controller observes |

Mixing these two is the source of most operator bugs.

## Key principles

- **Idempotence** — reconcile must produce identical results regardless of how many times it runs
- **OwnerReferences** — set on all child resources for automatic cascading deletion
- **Finalizers** — required for safe cleanup of external resources before deletion
- **Status conditions** — use standard `metav1.Condition` shape, not custom fields
- **Never block** — no `time.Sleep`, no long-running HTTP calls without context

## Common mistakes

- Imperative reconciliation ("create if not exists" without checking actual state)
- Missing status subresource (breaks `r.Status().Update()`)
- Long-running reconcile that starves the work queue

# Reconcile Loop Reference

## Five-step structure

```go
func (r *MyReconciler) Reconcile(ctx context.Context, req ctrl.Request) (ctrl.Result, error) {
    // 1. Fetch the CR
    // 2. Handle deletion (finalizer check)
    // 3. Mark reconciliation in progress (status condition)
    // 4. Do idempotent work (CreateOrUpdate child resources)
    // 5. Update status conditions
}
```

## Idempotence

Use `controllerutil.CreateOrUpdate()` — reads current state, constructs desired state, creates or updates as needed. Always set controller references (`ctrl.SetControllerReference`).

## Error handling

| Situation | Return |
|-----------|--------|
| Permanent error | `ctrl.Result{}, nil` + set condition |
| Transient error | `ctrl.Result{}, err` (automatic backoff) |
| Scheduled retry | `ctrl.Result{RequeueAfter: 30s}, nil` |

**Never use `time.Sleep`** — it starves the work queue.

## Status management

```go
// Correct
r.Status().Update(ctx, obj)

// Wrong — triggers spec reconciliation loop
r.Update(ctx, obj)
```

Track `ObservedGeneration` to distinguish user-initiated changes from controller progress.

## Performance

- Complete typical reconciliation in under 30 seconds
- For longer tasks: break into phases with `RequeueAfter` or offload to a separate Job
- Don't read the same resource multiple times in one reconcile pass

## Anti-patterns checklist

- [ ] No `time.Sleep` in reconcile
- [ ] No `r.Update()` for status-only changes
- [ ] No `os.Exit` / `panic` / `log.Fatal`
- [ ] All HTTP calls receive `ctx`
- [ ] Finalizer added before any external resource is created
- [ ] Finalizer removed only after external cleanup succeeds

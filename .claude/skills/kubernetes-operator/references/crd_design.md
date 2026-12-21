# CRD Design Reference

## Required components

Every production CRD must have:

### 1. Status subresource
```yaml
subresources:
  status: {}
```
Without it: `r.Status().Update(ctx, obj)` falls back to `r.Update` and status changes trigger unwanted reconciliation loops.

### 2. Conditions array
```yaml
conditions:
  type: array
  items:
    type: object
    required: [type, status, lastTransitionTime]
```
Follow the standard `metav1.Condition` shape.

### 3. observedGeneration
Lets users know whether status reflects current spec or an older version.

### 4. Printer columns
Essential for readable `kubectl get` output:
```yaml
additionalPrinterColumns:
  - name: Phase
    jsonPath: .status.phase
    type: string
  - name: Ready
    jsonPath: .status.conditions[?(@.type=="Ready")].status
    type: string
  - name: Age
    jsonPath: .metadata.creationTimestamp
    type: date
```

## Design principles

- **Validate declaratively** — use OpenAPI schema constraints, not controller-side validation
- **Default to Namespaced scope** — cluster-scoped CRDs can't be RBAC-restricted by namespace
- **Plan versioning early** — `v1alpha1` → `v1beta1` → `v1`; add conversion webhooks when field shapes change
- **Avoid `x-kubernetes-preserve-unknown-fields: true`** at root — disables structural validation

## Naming conventions

- Groups: reverse-domain (`apps.example.com`)
- Kind: PascalCase
- Plural: lowercase
- Short names: brief, no conflicts

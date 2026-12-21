---
name: tdd
description: Test-driven development workflow for this Go operator repo. Use when adding new features or reconcile logic to guide writing tests first, one behavior at a time.
---

## Philosophy

Tests verify behavior through public interfaces, not implementation details. A good test survives a full internal refactor — if renaming an unexported function breaks a test, the test is wrong.

**Good:** test through the exported API / reconcile result, assert on observable outcomes (CR status, created objects, returned error).
**Bad:** assert on private struct internals, count helper calls, reach into unexported state.

Existing examples to follow: `operator/main_test.go` — table-driven `t.Run(...)` subtests, pure helpers (`decodeAll`, `render`, finalizer helpers) tested through their signatures, no mocks. Integration behaviour lives behind the `integration` build tag and runs on envtest.

## Anti-Pattern: Horizontal Slicing

**Do not write all tests first, then all implementation.** This produces tests that verify imagined behavior and break on unrelated changes.

```
WRONG:  RED: test1, test2, test3 → GREEN: impl1, impl2, impl3
RIGHT:  RED→GREEN: test1→impl1,  RED→GREEN: test2→impl2, ...
```

One test → one implementation → repeat.

## Workflow

### 1. Plan (before writing any code)
- [ ] Confirm the public interface (function signature, reconcile contract, CR status transition)
- [ ] List the behaviors to test (not implementation steps)
- [ ] Identify the most critical behaviors — you can't test everything
- [ ] If the new code touches the cluster (client-go, apply), prefer extracting pure functions (like `render` / `decodeAll`) so logic is testable without envtest

### 2. Tracer Bullet
Write ONE test for the most important behavior. Run it — watch it fail. Write minimal code to pass it. Prefer table-driven subtests:

```go
func TestResolveRedirect(t *testing.T) {
    cases := []struct {
        name, base, orgHost, want string
    }{
        {"default uses org host", "", "ai-trust-acme.example.com", "https://ai-trust-acme.example.com/oauth2/callback"},
        {"base override for local dev", "http://localhost:8080", "ignored", "http://localhost:8080/oauth2/callback"},
    }
    for _, tc := range cases {
        t.Run(tc.name, func(t *testing.T) {
            got := resolveRedirect(tc.base, tc.orgHost)
            if got != tc.want {
                t.Errorf("got %q, want %q", got, tc.want)
            }
        })
    }
}
```

### 3. Incremental Loop
For each remaining behavior:
- Write next subtest → confirm it fails
- Write minimal code to pass it
- Don't anticipate future tests

### 4. Refactor
After all tests pass:
- [ ] Extract duplication
- [ ] Simplify interfaces (fewer params, smaller surface)
- [ ] Run `make test` after each refactor step
- **Never refactor while RED**

## Mocking Rules

Mock / fake at **system boundaries only**:
- The Kubernetes API → use `controller-runtime`'s fake client (unit) or envtest (integration), not hand-rolled mocks
- External HTTP (Keycloak, OpenFGA) → stub the transport
- Time / randomness

**Never mock your own packages or internal collaborators.** If you feel the urge, extract a pure function and test it directly. Reconcile logic that needs a real API server belongs in an `//go:build integration` file tested via envtest.

## Checklist Per Test
```
[ ] Test name describes behavior, not implementation
    ("TestReconcile_EmptyOrg_Degrades" not "TestReconcile_ReturnsResult")
[ ] Uses the exported/observable interface (CR status, returned error, created objects)
[ ] Would survive an internal refactor
[ ] Code added is minimal for this test only
[ ] No speculative features added
```

## Running Tests

From `operator/`:
```sh
# Unit tests — OPENFGA_STORE_ID satisfies mustEnv (no real store contacted)
OPENFGA_STORE_ID=test-store make test

# Integration (envtest) — install the test control plane once:
go install sigs.k8s.io/controller-runtime/tools/setup-envtest@release-0.24
OPENFGA_STORE_ID=test-store make test-integration
```

These are exactly the steps the `run-tests` CI pipeline runs (`.github/workflows/pr-tests.yml`), so green locally means green on the PR.

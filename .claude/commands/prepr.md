---
name: prepr
description: Pre-PR readiness check. Reviews all changes on the current branch thoroughly — correctness, code quality, consistency, and security — with the goal of zero reviewer comments after the PR opens.
---

You are performing a thorough pre-PR review of this branch. Your goal is flawless changes ready for a Pull Request.

## Step 1 — Understand the diff

Run `git diff main...HEAD --stat` to see what changed, then read every changed file completely. Do not skim.

## Step 2 — Run the pipeline locally

From `operator/`, run the same steps the `run-tests` CI pipeline runs:
```sh
make fmt && make vet && OPENFGA_STORE_ID=test-store make test && OPENFGA_STORE_ID=test-store make test-integration
```
If anything fails, note it in the report — do NOT fix it yet.

Also check: does the new code have tests? New reconcile branches, helpers, and status transitions should have unit or envtest coverage. Flag if missing.

## Step 3 — Multi-angle review

For each changed file, check:

**Correctness**
- Logic bugs, off-by-one errors, wrong conditions
- `err != nil` handling — every returned error checked; errors wrapped with context, not swallowed
- `defer` correctness — Close/Unlock deferred, not leaked; no `defer` in a loop that should close each iteration
- Context propagation — `ctx` threaded through all client calls; no `context.Background()` where the request ctx belongs
- Goroutine leaks — every started goroutine has a clear exit path tied to ctx cancellation
- Nil-safety — nil map/pointer dereferences, especially in template token maps and CR spec access
- Reconcile idempotency — re-running reconcile on the same state must not duplicate objects or flap status
- Requeue / error paths — transient failures requeue, terminal failures set a clear status condition
- Edge cases — empty org, zero replicas, missing optional spec fields

**Consistency with codebase**
- Follows the patterns and rules in `CLAUDE.md`?
- Fail-fast env vars use `mustEnv(k)`; optional vars use `env(k, default)` — no silent defaults for required config
- New env vars documented in `CLAUDE.md` and defaulted safely in `operator/config.go`
- FGA schema files NOT hand-edited (seeded by the provision job)
- Matches the style of adjacent files (imports grouped, naming, error message phrasing)
- New files in the right place (`operator/`, `charts/`, `config/`, `crds/`, `scripts/`)
- `gofmt`-clean (Step 2's `make fmt` catches this)

**Code quality**
- Dead code, unused imports/vars (caught by `go vet` / build)
- Duplicated logic that could be shared
- Functions doing too much
- Magic strings/numbers without explanation (template token names, status reasons)

**Security**
- No hardcoded credentials or tokens; secrets come from mounted Secrets
- No sensitive data logged (client secrets, kubeconfig contents, tuples)
- All external input (CR spec, Keycloak/OpenFGA responses) is untrusted — validate before use in names, hosts, or paths
- No `.env` / `.state/` / generated secrets committed (never read `.env` itself)
- Template rendering rejects unresolved tokens (don't ship a manifest with a live `__TOKEN__`)

**Infrastructure (for chart / manifest / script changes)**
- Helm values changes: image tags are Docker build numbers (`v21`, …), independent of the `CHANGELOG.md` semver
- New manifest templates: all `__TOKEN__` placeholders have a corresponding entry in the reconciler's token map AND in `main_test.go`'s `TestRender` map
- `docker build` calls pin `--platform linux/amd64`
- Shell scripts under `scripts/`: `set -e` style failure gating, no unquoted expansions
- Federated-mode code paths guarded by `FEDERATION_MODE` / `REMOTE_KUBECONFIG` pre-flight checks

## Step 4 — Report findings, wait for permission

**Do NOT touch any code yet.** Present findings grouped by severity:
- **Failing checks** — fmt/vet/test/integration failures from Step 2 (name + message)
- **Bugs** — things that would cause incorrect behaviour
- **Quality / cleanup** — dead code, consistency issues
- **Clean** — explicitly confirm files that were clean

For each finding, describe the problem and the specific fix. Then ask:
"Should I go ahead and fix all of these, or are there any you'd like to skip?"

Wait for the user's response before writing a single line of code.

## Step 5 — Apply only the approved fixes

Apply exactly the fixes the user approved. Skip anything they said to leave alone. Re-run Step 2 after fixing.

## Step 6 — Final summary

Report what you changed, grouped by the same severity categories. Note explicitly anything you skipped at the user's request.

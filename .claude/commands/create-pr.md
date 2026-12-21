---
name: create-pr
description: Create a pull request with a conventional-commit title. Derives the title from the branch's changes, then commits, pushes, and opens the PR against main.
---

Create a pull request for the `ai-trust-platform-operator` repository.

## Title format

```
<type>[(<scope>)][!]: <description>
```

- **type** — required, one of the types below.
- **(scope)** — optional lowercase component name, no spaces. Omit for repo-wide changes.
- **!** — optional, marks a breaking change.
- **description** — required, non-empty, no leading whitespace, imperative mood.
- Never put an issue number in the title (`fix(#144): …`). Link it in the PR body with `Fixes #<n>`.

| Type | When to use |
|---|---|
| `feat` | New user- or API-visible feature (new CRD field, reconcile behaviour) |
| `fix` | Bug fix |
| `refactor` | Code restructuring — no feature, no bug fix |
| `docs` | Documentation only (README, CLAUDE.md, CHANGELOG) |
| `test` | Adding/updating tests, no production change |
| `chore` | Maintenance: dep bumps, renames, tooling |
| `build` | Build system / dependency changes (Dockerfile, go.mod, Makefile) |
| `ci` | CI/CD config (`.github/workflows/`) |
| `perf` | Performance improvement |
| `style` | Formatting/whitespace, no logic change |
| `revert` | Reverts a previous commit |

Typical scopes in this repo: `operator`, `controller`, `config`, `helm`/`charts`, `crds`, `scripts`, `install`.

Example: `feat(controller): add federated realm-gate pre-flight check`

## Steps

1. **Confirm the branch.** Run `git branch --show-current`.
   - If it is `main`, stop and ask which feature branch to use.
   - Run `gh pr list --head <branch> --state all`. If a PR already exists, show it and ask whether to push to it or abort.

2. **Determine what changed.** If this session already implemented the changes, use that context. Otherwise:
   ```sh
   BASE=$(git merge-base HEAD "$(git rev-parse --abbrev-ref --symbolic-full-name @{u} 2>/dev/null || echo main)")
   git diff "$BASE" --stat && git log "$BASE"..HEAD --oneline
   ```

3. **Pre-flight the test suite locally** (so the pipeline is green on first run). From `operator/`:
   ```sh
   make fmt && make vet && OPENFGA_STORE_ID=test-store make test
   ```
   Integration tests need `setup-envtest` (see `tdd` command). Fix anything red before opening the PR.

4. **Compose the title** — pick `type` from the table, add `scope` only if the change is isolated to one component, write a short imperative description.

5. **Commit any uncommitted work.** Run `git status`; `git add` the intended files and `git commit`. Do NOT commit `.env` files, `.state/` directories, or generated secrets.

6. **Push:** `git push -u origin HEAD`.

7. **Open the PR:** `gh pr create --base main --title "<title>" --body "<summary>\n\nFixes #<n>"`.
   Put the issue link (if any) in the body, not the title. Include a short **Test plan** section.

8. **Trigger CI (optional, label-gated):** the operator test pipeline (`.github/workflows/pr-tests.yml`) runs only when the `run-tests` label is on the PR. Add it with:
   ```sh
   gh pr edit <pr-number> --add-label run-tests
   ```
   To re-run after new commits, remove and re-add the label.

# Independent acceptance: quickstart proof

```sh
python -m pip install -e ".[dev]"
repoops fixtures/accepted.json --out artifacts/accepted.json
repoops fixtures/rejected-out-of-scope.json --out artifacts/rejected.json
repoops fixtures/indeterminate-stale-state.json --out artifacts/indeterminate.json
```
The latter two commands deliberately exit 2. Inspect generated JSONs: ACCEPTED for permitted change, REJECTED for out-of-scope change, INDETERMINATE for stale state. CI verifies these controls and exercises real worktree rollback, path escapes, dirty state and read-only GitHub evidence. [CI](../.github/workflows/ci.yml) · [Architecture](ARCHITECTURE.md). No fixture result proves general autonomous delivery.

## Release policy
Update changelog for changes to observable contracts, record exact source/tool versions and schema, demonstrate positive and negative controls and rollback before tagging. No public package or stability claim from CI alone.

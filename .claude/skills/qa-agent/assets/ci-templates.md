# CI Templates — wiring the four test tiers

QA is only as valuable as its automation. These are starting points for the tiers in
`references/pipeline-and-state.md`. Adapt the commands to the stack `detect_test_stack.py` found —
the *structure* (which tier runs what) is the reusable part.

## Test commands by stack (fill into the tier jobs)

| Stack | Unit | Coverage | Integration | E2E |
|---|---|---|---|---|
| Go | `go test ./...` | `go test -cover ./...` / `-race` | `go test -tags=integration ./...` | Playwright/Cypress |
| Python | `pytest -q` | `pytest --cov=pkg --cov-report=xml` | `pytest -m integration` | Playwright |
| Node/TS | `vitest run` / `jest` | `--coverage` | `vitest run integration/` | `playwright test` / `cypress run` |
| JVM | `mvn test` / `gradle test` | jacoco | `mvn verify -Pintegration` | Playwright |

Scanners (stack-agnostic, run in pre-merge): `gitleaks detect` (secrets), a dependency audit
(`npm audit` / `pip-audit` / `govulncheck`), and SAST (`semgrep ci`).

## GitHub Actions — pre-merge (PR gate)

```yaml
name: qa-pre-merge
on:
  pull_request:
    branches: [ main ]

jobs:
  unit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      # --- set up the detected language toolchain here (setup-go / setup-python / setup-node) ---
      - name: Unit tests + coverage
        run: <UNIT_TEST_COMMAND_WITH_COVERAGE>     # e.g. pytest --cov=pkg --cov-report=term-missing

  integration:
    runs-on: ubuntu-latest
    services:                                       # ephemeral deps via service containers
      postgres:
        image: postgres:16
        env: { POSTGRES_PASSWORD: test }
        ports: [ "5432:5432" ]
        options: >-
          --health-cmd "pg_isready" --health-interval 10s --health-timeout 5s --health-retries 5
    steps:
      - uses: actions/checkout@v4
      - name: Run migrations then integration tests
        run: <INTEGRATION_TEST_COMMAND>            # points at localhost:5432 (the throwaway DB)

  contract:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: API contract (schema conformance)
        run: |
          # start the app in the background, then validate against the spec
          <START_APP> &
          npx wait-on http://localhost:8000/health
          schemathesis run openapi.yaml --base-url http://localhost:8000    # if OpenAPI present

  e2e-critical:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Critical-path E2E (small subset)
        run: npx playwright test --grep @critical      # tag the must-never-break journeys @critical

  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Secrets
        run: gitleaks detect --no-banner
      - name: Dependencies (SCA)
        run: <DEP_AUDIT_COMMAND>                    # npm audit --audit-level=high / pip-audit / govulncheck
      - name: SAST
        run: semgrep ci                             # fails on findings per ruleset
```

## GitHub Actions — pre-deploy (release gate)

```yaml
name: qa-pre-deploy
on:
  push:
    tags: [ "v*" ]

jobs:
  full-regression:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: <FULL_UNIT_AND_INTEGRATION_SUITE>
      - name: Full E2E
        run: npx playwright test               # all browsers/projects, all journeys

  load:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Load test vs staging (SLO gate)
        run: |
          python .qa/skills/qa-agent/scripts/load_test.py \
            "$STAGING_URL/api/critical" -c 50 -d 60 --ramp 10 \
            --slo-p95 400 --slo-error-rate 0.5    # exits non-zero -> fails the release if SLOs breached
        env: { STAGING_URL: ${{ secrets.STAGING_URL }} }

  dast:
    runs-on: ubuntu-latest
    steps:
      - name: OWASP ZAP baseline vs staging
        run: docker run -t ghcr.io/zaproxy/zaproxy zap-baseline.py -t "$STAGING_URL"
        env: { STAGING_URL: ${{ secrets.STAGING_URL }} }
```

## Post-deploy smoke (halt/rollback on failure)

Run immediately after any deploy; a non-zero exit should stop the rollout.

```yaml
  post-deploy-smoke:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Smoke the live target
        run: |
          python scripts/smoke_check.py --suite .qa/suites/smoke.json --retries 5 --retry-wait 3
          # exit 1 => the deploy is unhealthy; trigger rollback in the next step / deploy tool
```

## Pre-commit hook (fast local gate)

`.git/hooks/pre-commit` (or via the `pre-commit` framework) — keep it to seconds:

```bash
#!/usr/bin/env bash
set -e
gitleaks protect --staged --no-banner        # block committing secrets
<AFFECTED_UNIT_TEST_COMMAND>                  # e.g. vitest related --run $(git diff --cached --name-only)
<LINT_AND_TYPECHECK_COMMAND>
# optional: smoke a locally-running dev server
# python scripts/smoke_check.py --url http://localhost:3000/health --retries 2
```

## Notes

- **Cache dependencies** (`actions/cache` / `setup-*` caching) so the fast tiers stay fast.
- **Fail the build on real issues, not noise** — tune scanner severity gates so red always means
  something, or the team learns to ignore it.
- **Diff-aware on-change:** locally and in fast tiers, run only tests related to changed files
  (`vitest related`, `jest --findRelatedTests`, `go test` on changed packages) — full suites belong
  at pre-merge/pre-deploy.
- **Load and DAST need a real target** — always staging, never prod, and confirm the target via
  secrets/env, never hard-coded.
- Adjust the `load_test.py` path to wherever the skill is installed (shown here under
  `.qa/skills/qa-agent/` as one convention).

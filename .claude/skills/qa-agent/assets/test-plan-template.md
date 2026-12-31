# Test Plan — <product / feature>

> Stage 2 deliverable. Lead with the risk ranking and critical journeys — those decisions drive
> everything below. Be specific; a plan of generic intentions ("improve coverage") is a failed
> plan. Fill every section with real names from the repo.

## 1. Scope & risk ranking

The modules and journeys to cover, ordered by **blast radius × likelihood of breaking**. Assign
each to the right level per the pyramid. State explicitly what is out of scope and why.

| Area (module / journey) | Blast radius | Likelihood | Level(s) | Priority |
|---|---|---|---|---|
| e.g. `charge()` / checkout | catastrophic (money) | high (changes often) | unit + integration + 1 E2E | P0 |
| e.g. auth / login | catastrophic | medium | unit + API authz/authn + 1 E2E | P0 |
| e.g. `formatDate()` | low | low | unit only | P3 |

**Out of scope (and why):** …

## 2. Critical user journeys (the must-never-break list)

The handful of flows that mean "the product works". Each gets an E2E test.
1. …
2. …

## 3. Coverage targets

Coverage is a gap-finder, not a vanity number.

| Area | Target | Rationale |
|---|---|---|
| Critical paths (money/auth/data-mutating) | high (e.g. 90%+ branch) | catastrophic if wrong |
| Core business logic | e.g. 80% | main product value |
| Everything else | floor (e.g. 60%) | catch gross gaps |

## 4. Test data & environment strategy

- **Test data:** factories/builders used (`makeUser`, …); how isolation is guaranteed.
- **Per-tier environment:**
  | Tier | Runs against | Isolation |
  |---|---|---|
  | Unit | in-process, no external | pure |
  | Integration | ephemeral (testcontainers / disposable schema) | per-run |
  | E2E | dedicated test/staging deploy | test accounts, never prod writes |
  | Load | dedicated staging (sized like prod) | never prod/shared without confirmation |
  | Smoke (post-deploy) | real target | read-only against prod |

## 5. Flakiness & determinism policy

How time, randomness, network, and concurrency are controlled. Quarantine + root-cause policy for
any flake (flakes are bugs, not a resting state).

## 6. Tooling per level

| Level | Runner / tool |
|---|---|
| Unit | … (pytest / Vitest / go test / JUnit) |
| API / contract | … (httptest / TestClient / supertest / schemathesis / Pact) |
| Integration | … (testcontainers / in-memory) |
| E2E | … (Playwright / Cypress) |
| Load | scripts/load_test.py (baseline) → k6/Locust if needed |
| Smoke | scripts/smoke_check.py |
| Security | SCA/SAST/DAST/secret scanners + authz/authn + safe-handling tests |

## 7. Performance SLOs (if load testing)

- p95 latency target: … at … RPS
- error-rate target: …
- Load-test target environment + agreed blast radius: … (confirmed with user? Y/N)

## 8. CI tiers

| Tier | Runs |
|---|---|
| Pre-commit | affected unit + lint + type + fast smoke + secret scan |
| Pre-merge | full unit + integration + API contract + critical-path E2E + SCA/SAST + authz/authn |
| Pre-deploy | full regression + full E2E + load/perf vs staging + DAST |
| Post-deploy | smoke/synthetic + health |

## 9. Open questions / needed from the user

- …

---
*Gate: if this run builds heavy infra, load-tests a shared/prod environment, or touches many
files, get sign-off on this plan before Stage 3. Small scoped asks skip the gate.*

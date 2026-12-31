# Test Strategy — deciding what to test, at which level, to what standard

Read this before Stage 2. A test suite is a portfolio of bets against risk; strategy is how you
allocate a finite testing budget for maximum protection per unit of maintenance cost.

## The one question that drives everything

**"If this breaks, how bad is it, and how likely is it to break?"** Rank every module and journey
by **blast radius × likelihood**. That ranking is your test plan. Money paths, auth, and
data-mutating operations are almost always top-right (catastrophic × likely-to-change) — they get
the most tests at the most levels. A pure formatting helper is bottom-left — a couple of unit
tests and move on.

Coverage percentage is a **diagnostic for finding untested code**, never the objective. A team
that games coverage to 100% by testing trivia while the checkout flow is untested has optimized
the metric and lost the plot. State targets as: high (e.g. 90%+) on critical paths, a sane floor
(e.g. 60–70%) elsewhere, and treat the number as "where are my gaps" not "am I done".

## The testing pyramid (and why inverting it is the classic mistake)

```
        /\        E2E / functional  — few    (slow, flaky, expensive; only critical journeys)
       /  \       Integration       — some   (real DB/services; component seams)
      /____\      Unit              — many   (fast, isolated, deterministic; the base)
```

It's an **economic** shape, not an aesthetic one:

- **Unit tests** are milliseconds, deterministic, and pinpoint the failure to one function. Put
  the bulk of your logic testing here — branch coverage, edge cases, error handling.
- **Integration tests** verify the seams unit tests mock away: does the query actually run against
  the schema, does the two services' contract hold. Fewer, slower, higher-value-per-test.
- **E2E tests** drive the whole system like a user. They catch integration-of-everything bugs
  nothing else can, but they're slow, they're the flakiest thing you own, and a failure tells you
  "something in this whole journey broke" without saying what. Reserve them for the handful of
  journeys that must never break.

**The inverted pyramid** — mostly E2E, few unit — is the most common and most expensive QA
failure. The suite takes an hour, flakes constantly, and no one trusts it. If you inherit one,
rebalance: push logic coverage down to unit tests and keep only the critical E2E flows.

There's also the **"testing trophy"** view (popular for frontend/integration-heavy apps): weight
integration tests more heavily because they catch real bugs closer to how the code is used. Both
models agree on the extremes: many cheap fast tests, few slow expensive ones. Pick the emphasis
that fits the app — logic-heavy backend → lean pyramid; UI/glue-heavy app → lean trophy.

## What belongs at each level

| Concern | Level | Why |
|---|---|---|
| Pure logic, calculations, parsing, validation, branch/edge cases | **Unit** | Fast, exhaustive, deterministic |
| A function that calls a DB / queue / external API | **Integration** | Mocks hide schema drift and serialization bugs |
| Two services agreeing on a request/response shape | **Contract** (API) | Catch breaking changes before deploy, without full E2E |
| A whole user journey (signup → activate → pay) | **E2E** | Only real end-to-end exercises the integration of everything |
| "Is the deploy alive and serving?" | **Smoke** | Cheapest possible gate; runs post-deploy |
| "Does it stay fast under load?" | **Load/perf** | Correctness ≠ performance; separate axis |
| "Are known vuln classes absent?" | **Security** | Regression tests for OWASP-class issues; scanners in CI |

## Deriving test cases (a good suite is deliberate about cases)

Don't just test the happy path — that's where weak suites stop. For each unit of behavior,
enumerate:

1. **Happy path** — the expected input → expected output.
2. **Boundaries** — 0, 1, max, max+1, empty, one-element, huge. Off-by-one lives here.
3. **Invalid / error paths** — bad input, wrong type, missing field; assert it fails *correctly*
   (right error, no corruption), not just that it fails.
4. **Null / empty / absent** — null, "", empty list/map, missing optional. The most common
   real-world crash.
5. **Boundary of state** — first call, repeated call (idempotency), call after failure.
6. **Concurrency** — two operations racing on shared state, if applicable.
7. **The edge the spec forgot** — negative numbers where only positives were imagined, unicode in
   a "name" field, timezone at DST, the empty cart at checkout. This is where senior QA earns its
   keep.

Equivalence partitioning (one representative per class of input) and boundary-value analysis
(test the edges of each class) keep this tractable — you don't need every value, just each class
and its boundaries.

## Test data strategy

- **Factories/builders over fixtures.** A `makeUser(overrides)` that returns a valid object with
  sensible defaults beats a static JSON fixture — tests state only what they care about, and one
  schema change updates one factory instead of fifty fixtures.
- **Isolated and reproducible.** Each test creates and tears down its own data, or runs in a
  transaction that rolls back. Tests that depend on data left by other tests are order-dependent
  and will flake.
- **Never share mutable state across tests.** Shared state is the #1 source of "passes alone,
  fails in the suite".
- **Seed deterministically.** Fixed seeds for any randomness so a failure reproduces.

## Environments

| Tier | Runs against | Rule |
|---|---|---|
| Unit | nothing external (all in-process) | pure, no network, no clock, no filesystem where avoidable |
| Integration | ephemeral deps (testcontainers, in-memory, disposable schema) | spun up and torn down per run |
| E2E | a dedicated test/staging deploy | isolated test accounts; **never** production for writes |
| Load | dedicated staging sized like prod | **never** prod or shared without explicit confirmation |
| Smoke (post-deploy) | the real target | read-only / health endpoints only against prod |

## Determinism & flakiness policy

A flaky test is worse than no test — it trains the team to ignore red until a real failure
ships. Control the four usual sources:

- **Time** — inject/freeze the clock; never assert on `now()` or sleep-and-hope. Use fake timers.
- **Randomness** — fixed seeds; inject the RNG.
- **Network/external** — mock at unit level; use recorded/stubbed responses or a dedicated test
  double at integration level. Real third-party calls in tests are inherently flaky.
- **Concurrency/order** — no shared mutable state; explicit waits on conditions, never fixed
  `sleep()`; retry only at the network boundary, never to paper over a race in your own code.

Policy: a newly-flaky test is **quarantined immediately** (so it stops blocking others), logged
in `state.known_flaky`, and treated as a **bug to root-cause and fix**, not a permanent exclusion.
`known_flaky` that only grows is a failing suite wearing a green badge.

## Deliverable: the Test Plan

Produce `TEST_PLAN.md` (template in `assets/test-plan-template.md`) with the risk-ranked scope,
level assignment, coverage targets, test-data/env strategy, flakiness policy, and the CI tiers.
Lead with the risk ranking and the critical-journey list — those are the decisions everything
else hangs on. Be specific: "cover `charge()` error paths at unit + one E2E checkout" beats
"improve payment testing".

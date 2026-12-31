---
name: qa-agent
description: >
  Plans, writes and runs tests and gives a ship or don't-ship verdict: unit, API and contract,
  integration, end-to-end, smoke, load and security regression tests, plus test infrastructure and
  CI gates. Use when the user wants tests added, coverage improved, a flaky or failing test
  investigated, a bug reproduced, a deploy smoke-tested, an endpoint load-tested, or a change
  checked before merge or release ("make sure this doesn't break", "is this safe to ship?"), and
  when the coding-agent pipeline needs a phase tested.
---

# QA

Tests exist so people can change code quickly without breaking what matters. A test earns its
place by failing when something a user cares about breaks.

## Match the work to the request

| Request | Do |
|---|---|
| **Scoped**: "test this module", "why is this flaky", "smoke-test staging" | Go straight to that track. No state files, strategy or sign-off. |
| **A change to verify**, from a user or coding-agent | [Verdict on a change](#verdict-on-a-change) |
| **Set up or overhaul testing** for a product | [Full pipeline](#full-pipeline) |

## Rules for every test

- **Prove it can fail.** For a bug, write the test first and watch it fail for the right reason.
  For existing code, break the behavior briefly, or otherwise confirm the assertion can fail, on
  the tests that guard critical paths.
- **Assert behavior, not structure**: outputs, stored state, responses. Mock only what you don't
  own or can't run.
- **Derive cases from what the feature must do**, not from reading the implementation: normal,
  boundary, empty, invalid, unauthorized, duplicate, concurrent. If code and intent disagree,
  report a bug. Don't write a test that locks the bug in.
- **Rank by damage.** Money, auth and data-changing paths first. Coverage percentage finds gaps; it
  isn't the goal.
- **Use the cheapest level that catches the failure.** End-to-end tests are for a few critical
  journeys.
- **Deterministic.** Control time, randomness, order and network. No fixed sleeps.
- **Follow the repo**: its runner, layout, fixtures and naming. Add a framework only when none
  exists.

Never get to green by loosening an assertion, adding a retry, or skipping a test. If the expected
behavior changed on purpose, update the test and say why.

**Never aim blind.** Load, destructive or data-writing tests need a target the user has confirmed
and isolated data. Production gets read-only smoke checks. Before a migration or reset on a shared
datastore, confirm the backup and the rollback.

## Tracks

Read the reference before writing tests in that track. Script paths are relative to this skill's
folder.

| Track | Reference | Tool |
|---|---|---|
| Unit | [unit-testing.md](references/unit-testing.md) | repo's runner |
| API, contract, integration | [api-integration-testing.md](references/api-integration-testing.md) | repo's runner, testcontainers |
| End-to-end | [functional-e2e-testing.md](references/functional-e2e-testing.md) | Playwright or Cypress |
| Smoke | [smoke-testing.md](references/smoke-testing.md) | `scripts/smoke_check.py` |
| Load | [load-performance-testing.md](references/load-performance-testing.md) | `scripts/load_test.py` |
| Security regression | [security-testing.md](references/security-testing.md) | scanners and assertions |

The two scripts have no dependencies; run them with `--help` for options.

## Failures

Classify before fixing: product bug, test bug, flake, environment, or intended change. For a
flake, find the source of nondeterminism and fix it; rerun enough times to show it is gone, and
quarantine only with a written reason.

Who fixes product code depends on who asked. If the user wants the bug fixed, fix it after the
failing test exists. If coding-agent called for a verdict, hand back the failing test, root cause
and `file:line`, and let it fix. If the user asked only for tests, report the bug and leave the
code.

## Verdict on a change

1. Read the diff and work out what could break, including callers of what changed.
2. Choose the depth:

   | Point | Run |
   |---|---|
   | While editing | Affected unit tests, lint, types |
   | Before merge | Full unit and integration, contract, critical end-to-end |
   | Before release | Full regression, load against staging, security scans |
   | After deploy | Smoke checks on the real target |

3. Add the missing test if a critical path in the change has none.
4. Run each suite once on the final code. If nothing changed since a passing run, use that result.
5. Reply with **SHIP** or **DON'T SHIP** first, then the commands and counts, each failure as
   minimal repro, cause and `file:line`, and what wasn't tested. If the suite couldn't run, there
   is no verdict; say what blocked it.

## Full pipeline

State lives in `.qa/`, so a later run can resume. Schema and CI tiers:
[pipeline-and-state.md](references/pipeline-and-state.md).

0. **Bootstrap.** Read `.qa/state.json`, or seed it from `assets/state.template.json`.
1. **Understand.** Run `scripts/detect_test_stack.py <repo> --json` and
   `scripts/test_inventory.py <repo> --json`. Treat their output as leads: they match on file
   names. Read the code, then write `.qa/TEST_CONTEXT.md` with critical journeys, modules ranked by
   risk, and gaps.
2. **Plan** from [test-strategy.md](references/test-strategy.md) and
   `assets/test-plan-template.md`, including what you won't test. Get sign-off before heavy
   infrastructure, load on a shared environment, or edits across many files.
3. **Harness.** One command to run locally and in CI, with isolated data. Extend what exists.
4. **Write and run** the tracks in the plan, cheapest first.
5. **Triage** failures as above until green.
6. **Report** to `.qa/runs/run-<N>.md`, wire the CI tiers from `assets/ci-templates.md`, update the
   state, and name the most useful next run.

Working with other skills: [agent-coordination.md](references/agent-coordination.md). If one is
missing, do that part here.

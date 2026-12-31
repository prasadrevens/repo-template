# Pipeline & State — resumability + how QA plugs into CI

The QA pipeline is built to run **repeatedly** and to be **invoked by a coding agent** on every
change. State makes each run resume instead of restart; the CI tiering makes QA a continuous
stage instead of a one-time event.

## Where state lives

```
<repo>/
  .qa/
    state.json              # single source of truth for pipeline progress
    TEST_CONTEXT.md         # Stage 1 output (the brief)
    TEST_PLAN.md            # Stage 2 output (the strategy)
    runs/
      run-1.md              # per-run reports
      run-2.md
    suites/                 # optional: generated smoke.json, load configs, etc.
```

Tests themselves live where the framework expects them (co-located `*_test.go`, `tests/`,
`e2e/`, etc.) — `.qa/` holds only pipeline metadata and QA-authored artifacts, never the tests.

## State schema

Seed from `assets/state.template.json` on the first run. Fields:

- `product` — canonical product name once known.
- `repo_root` — absolute or repo-relative root path.
- `primary_language`, `test_runners` — from `detect_test_stack.py`; cached so later runs skip
  re-detection unless the stack changed.
- `run_count`, `last_run` — bookkeeping.
- `skill_registry` — for each capability (`coding`, `security`, `frontend`, `backend`) the
  id/path of the discovered agent/skill or `null`; `domain` is a list.
- `tracks` — one entry per test level (`smoke`, `unit`, `api`, `integration`, `e2e`, `load`,
  `security`) with:
  - `status`: `pending` | `in_progress` | `done` | `waived`
  - `coverage_target`, `coverage_actual` (where measured)
  - `updated`: ISO timestamp
- `plan_approved.approved_by_user` — the Stage-2 gate boolean. Only meaningful for runs that hit
  the conditional gate (heavy infra / load vs shared env / sweeping changes). Small scoped asks
  don't set it.
- `known_flaky` — quarantined tests with the reason and the date quarantined. A non-empty list
  that never shrinks is a smell — flakes are bugs, not a resting state.
- `open_questions` — carry forward between runs.

## Resume logic (Stage 0)

1. If `state.json` is missing → first run; seed it; run the full pipeline (subject to the
   conditional gate).
2. If present → read it and pick the **entry point**:
   - Any `pending`/`in_progress` track whose prerequisites are met → start there.
   - If the user named a specific track ("just add API tests", "load-test staging") → jump to it.
     Verify prerequisites lightly: E2E and load assume a runnable app; if the harness (Stage 3)
     isn't set up, do the minimum setup first.
   - If invoked by a coding agent with a diff → go to *Operating as a pipeline stage* (below):
     select the tier from the change, run it, return a verdict. Don't run the whole pipeline.
3. If the product/code changed materially since the last full run, offer a **refresh**:
   re-run `detect_test_stack.py` + `test_inventory.py`, diff against recorded coverage, and flag
   new untested risk before doing anything else.

## Idempotency rules

- Re-running a track **improves or reconciles**, never duplicates. Before adding a test, check
  whether an equivalent one exists; before wiring CI, check whether the workflow already runs it.
- Harness edits must be safe to run twice: no duplicate runner configs, no double-registered CI
  steps, no re-added dependencies.
- Every code/config-touching action is recorded in the run report so it can be audited or
  reverted.

## The CI / pipeline tiers (the heart of "QA as a stage")

QA is valuable in proportion to how automatically it runs. Wire these four tiers; each runs a
different depth so the fast ones stay fast and the thorough ones run off the critical path.

| Tier | Trigger | What runs | Budget | Purpose |
|------|---------|-----------|--------|---------|
| **On-change / pre-commit** | any code change (local hook / agent) | affected unit tests + lint + type-check + fast smoke | seconds | instant feedback; catch the obvious break |
| **Pre-merge / PR** | open/update PR | full unit + integration + API contract + critical-path E2E + SAST/deps scan | minutes | gate the merge; nothing broken enters main |
| **Pre-deploy / release** | cut a release / tag | full regression + full E2E + load/perf vs staging + full security scan | longer, async | prove the release candidate is fast and safe |
| **Post-deploy** | after deploy | smoke/synthetic checks + health against the real target | continuous | confirm prod is actually up; trigger rollback if not |

**Diff-aware selection** keeps the fast tiers fast: map changed files to the tests that exercise
them (the `test_inventory.py` pairing helps) and run only those on-change; expand to full suites
at pre-merge and release. A change to a shared util fans out to more tests than a change to one
leaf component — size the run to the blast radius.

## Operating as a pipeline stage (invocation by a coding agent)

When another agent calls QA after making a change, the contract is: *run the right tests, return
a verdict.*

1. **Identify the change** — the diff, the changed files, or the described area.
2. **Pick the tier** from the table above by where you are in the flow (a local edit → on-change;
   a PR → pre-merge; a release → pre-deploy) and the change's risk.
3. **Select tests** — diff-aware; don't run the world for a one-line change, but always include
   anything the changed code is on the critical path of.
4. **Return the verdict, not the logs.** For a pass: "green — ran N tests across these tiers."
   For a failure: the **minimal failing test + root cause + file:line**, ready to act on. The
   coding agent should be able to fix from your verdict without re-reading raw output.

## Multi-run cadence (typical, when a human drives it)

- **Run 1:** Stages 0–2 + unit + API layers set up and green, in CI.
- **Run 2:** integration + critical-path E2E; wire pre-merge tier.
- **Run 3:** load/perf against staging; SLO gate; security track with the security agent.
- **Later runs:** invoked per-change by the coding agent (pipeline mode) + refreshes on pivots.

Always end a run by naming the recommended next run so the pipeline has forward momentum.

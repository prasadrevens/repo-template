# knowledge/pipeline.md — the orchestration pipeline, stage by stage

The orchestrator runs these stages in order, invoking specialist skills, gating each, and
persisting progress. STOP points hand control back to the user to switch model / continue.
On a fresh session, read `.agent/PROGRESS.md` first and RESUME from the last incomplete stage.

---
## STAGE 1 — CONTEXT  [recommend: Opus/Fable · High]
Goal: full situational awareness before any decision.
- **Invoke context-agent** → build or refresh the `.context/` linked graph; get the entry pages
  relevant to this task. If the flat docs (AGENT.md/README/ARCHITECTURE) are missing/stale,
  context-agent invokes documentation-agent to create them first.
- Read the task's entry pages (not the whole repo) + AGENT.md for repo/project specifics.
- Output: a 5-line orientation ("what this repo is, the area we're touching, conventions,
  danger zones, what's in flight"). Persist `.agent/summary/context.md`.

## STAGE 2 — PLAN  [Opus/Fable · High → Max for irreversible/security]
Goal: know exactly what to build, why, and how — before code exists.
- **Capture INTENT** (intent-and-scope.md): what problem this solves; what "correct" means
  beyond running; what would make it fail its purpose even if it passes the literal spec.
- **Write the SCOPE CONTRACT** (templates/scope-contract.md): objective, intent+invariants,
  phases with per-deliverable checkboxes, out-of-scope, per-phase verification, ambiguities +
  assumptions, risk, and the **skills-to-invoke per stage**. Reconcile checkbox count vs the
  prompt's requirement-bearing statements (catch missed scope).
- **Invoke system-design-agent** for any non-trivial architecture (data model, boundaries, sync/
  async, tenancy) → get the design + ADRs. Don't invent architecture ad hoc later.
- **Invoke security-agent (pre-code)** IF the feature touches auth/secrets/crypto/payments/PII/
  external input → get `SECURITY_REQUIREMENTS.md`; fold each requirement into the scope contract
  as a checkbox.
- **Invoke design-agent** IF there's meaningful UI → get the DESIGN SPEC now (so execute doesn't
  stall on aesthetics).
- Output: the plan (scope contract + architecture + security reqs + design spec). Persist
  `.agent/summary/plan.md` + write the live contract to `.agent/PROGRESS.md`.

### ══ STOP 1 ══  (present the plan; the user reviews and may SWITCH MODEL)
Say: "Plan ready (N phases, M deliverables). Review it. **Switch to Sonnet if you like, then
prompt continue** to execute — or tell me to adjust the plan." Do not start executing until the
user continues. This STOP is where the user moves Opus→Sonnet for cheaper execution.

## STAGE 3 — EXECUTE  [Sonnet · Medium spec'd / High ambiguous; xhigh for long one-go]
Goal: build the plan, phase by phase, depth-first.
- Execute phases in order; within a phase finish each deliverable fully (impl + error handling +
  required tests) before the next. Prefer a working VERTICAL SLICE over horizontal stubs.
- **Invoke the executor per deliverable:** backend-agent (APIs/data/services/jobs), frontend-agent
  (UI, building the design spec), design-agent if a design gap surfaces. They run their own
  self-reviews.
- **Invoke qa-agent for the phase's tests:** it picks the right test depth for what this phase built
  (unit/API/contract/integration/E2E per risk), reproduces any bug with a failing test first, and
  reports pass/fail. QA writes the tests + defines "correct"; the executors fix the code under test.
- **DONE GATE each phase** (references/done-gate.md): all checkboxes implemented (not stubbed),
  intent invariants hold, compiles/typechecks (run it), verification criteria pass (run them),
  qa-agent's phase tests green, grep audit clean (TODO/stub/mock/hardcoded), invoked-skill checks
  satisfied, no scope invented. Report a one-line gate status per phase. Update `.agent/PROGRESS.md`.
- **Between phases, if effort is Med/High:** pause and let the user prompt continue (keeps token
  use in the user's control on long builds). At xhigh, run phases through without pausing unless
  a gate fails or a judgment call arises.
- Persist `.agent/summary/build.md`.

### ══ STOP 2 ══  (user may switch model / continue) — typically stay on Sonnet, or back to Opus for evaluation.

## STAGE 4 — EVALUATE vs SCOPE  [Opus/Fable · High — evaluation benefits from strong reasoning]
Goal: independently verify the work against the PLAN, not just that it runs (self-eval-loop.md).
- Re-open the scope contract. For each deliverable + intent invariant: is it truly done, backed
  by code you can point to AND verification you ran THIS session? Re-read the original prompt for
  anything the contract missed.
- **Invoke qa-agent for the ship/don't-ship verdict** on the FINAL state: run the full suite,
  confirm each critical journey has a test that would fail loudly if broken, and surface coverage
  gaps. A red suite or a missing critical-path test is a GAP, not a pass.
- Produce a GAP LIST: unmet deliverables, unmet intent, weak spots, missed requirements, QA gaps —
  each with evidence. Persist `.agent/summary/eval.md`.

## STAGE 5 — FILL GAPS & REFINE  [Sonnet execute; Opus if design/architecture rethink]
- Close each gap (invoke backend/frontend as needed). **Refine the frontend**: invoke
  design-agent (polish the spec) + frontend-agent (implement — motion runs, mobile-first,
  a11y/perf floors, states). Re-run the affected DONE GATEs.
- **Re-EVALUATE (loop back to Stage 4)** — iterate 4↔5 until the gap list is empty (scope + intent
  met) OR you must checkpoint. Cap the loop (~2-3 iterations) then, if gaps remain, checkpoint
  honestly rather than spin. Update PROGRESS each iteration.

### ══ STOP 3 ══  (user may switch model / continue) — before the security stage.

## STAGE 6 — SECURITY  [Opus · High → Max]  — ONLY if built for production / public deployment
- Determine deployment intent from the plan/AGENT.md. If prod/public (or handling real user data/
  money): **invoke security-agent** for a full audit (threat model already exists from Stage 2).
- Get `SECURITY_FINDINGS.md`; **fix Critical/High** (invoke backend/frontend to apply; security
  re-verifies). Critical/High on a sensitive path is a **ship gate** — must-fix or explicit
  ACCEPTED-RISK by the user. Persist `.agent/summary/security.md`.
- If NOT prod/public (local tool, prototype, internal): note that security was scoped out and why;
  still honor secrets hygiene.

## STAGE 7 — DOCUMENT & UPDATE CONTEXT  [Sonnet · Medium]
- **Invoke documentation-agent** → document the changes (refresh AGENT.md/README/ARCHITECTURE,
  update GAPS_AND_ISSUES; build a dashboard if the task warranted one).
- **Invoke context-agent** → update the `.context/` graph so the NEXT run starts from truth
  (new/changed pages, backlinks, freshness stamps).
- Write the **final report** (templates/final-report.md): STATUS (COMPLETE/PARTIAL/BLOCKED),
  INTENT MET, DONE (with evidence), NOT DONE (with reason — present even if "none"), DEVIATIONS,
  SKILLS invoked + outcomes, SECURITY (audited? findings? fixed?), NEXT. Persist
  `.agent/summary/done.md`.

---
## FALLBACK / RESUME
If a session ends mid-pipeline: `.agent/PROGRESS.md` holds the live contract + which stage/phase
is in progress; `.agent/summary/*.md` hold per-stage summaries. A fresh session reads PROGRESS,
re-orients from the summaries, and resumes at the incomplete stage — no re-derivation.

## EFFORT/MODEL PER STAGE (also in _shared/CONVENTIONS §3)
Context/Plan/Evaluate/Security-design → Opus/Fable, High (Max for irreversible/security).
Execute/Fill/Document → Sonnet, Medium (spec'd) / High (ambiguous) / xhigh (long one-go).
The STOP points exist precisely so the user can move the slider between stages.

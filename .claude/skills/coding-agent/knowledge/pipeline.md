# Full pipeline, stage by stage

For the full path in SKILL.md. The stage numbers, stops and file names are an interface: the human
workflow and the resume logic refer to them, so keep them as written.

## Contents
Progress files · 1 Context · 2 Plan · STOP 1 · 3 Execute · STOP 2 · 4 Evaluate · 5 Fill gaps ·
STOP 3 · 6 Security · 7 Document · Resume

## Progress files
`.agent/PROGRESS.md` holds the live scope contract, current stage, decisions and hand-off
outcomes. Update it at each gate. Each stage also leaves a short `.agent/summary/<stage>.md`:
`context`, `plan`, `build`, `eval`, `security`, `done`. Write them for a reader with no memory of
this session.

## Stage 1: Context (suggested: Opus or Fable, high)
- Invoke **context-agent** to build or refresh `.context/` and return the entry pages for this task.
- Read those pages and the repo's agent file, not the whole repo.
- Output five lines: what the repo is, the area being touched, conventions, danger zones, work in
  flight.

## Stage 2: Plan (suggested: Opus or Fable, high; max for irreversible decisions)
- Capture intent and write the scope contract (intent-and-scope.md). Compare its checkboxes with
  the request's requirements and add what is missing.
- **system-design-agent** if the data model, boundaries, sync/async or tenancy are open.
- **security-agent** (pre-code) if a sensitive surface is involved. Each item in
  `SECURITY_REQUIREMENTS.md` becomes a checkbox.
- **design-agent** if there is meaningful UI, so execution doesn't stall on look and feel.
- Record deployment intent: local, internal, or production/public. It decides Stage 6.

**STOP 1.** Present the phases, the deliverable count, assumptions, and any decision that needs
the user. Say that this is the point to switch to Sonnet for execution, and that "continue" starts
Stage 3. Write no implementation code before then.

## Stage 3: Execute (suggested: Sonnet, medium if well specified, high if ambiguous)
- Take phases in order. Finish each deliverable, with error handling and tests, before the next.
- **backend-agent** for APIs, data, services and jobs. **frontend-agent** for UI, built to the
  design spec.
- **qa-agent** picks the test depth for the phase, writes the tests and reports pass or fail. A bug
  gets a failing test before its fix.
- Pass references/done-gate.md, then report one line for the phase.
- Pause between phases if the user asked to approve each one. Otherwise continue until a gate fails
  or a decision needs them.

**STOP 2.** Report what was built and the gate results. Suggest Opus or Fable for evaluation.

## Stage 4: Evaluate (suggested: Opus or Fable, high)
Judge the work against the request, not against the effort spent (self-eval-loop.md).
- For every deliverable and invariant, point to the code and to a check run on the final state.
- Reread the original request for anything the contract missed.
- **qa-agent** gives the ship or don't-ship verdict: full suite, plus a test on each critical
  journey that would fail if it broke.
- Output the gap list with evidence. A red suite or an untested critical journey is a gap.

## Stage 5: Fill gaps (suggested: Sonnet; Opus if the design has to change)
- For each gap, decide whether the plan or the code was wrong. If the plan was, fix the contract
  first.
- Close gaps through the owning specialist. **design-agent** and **frontend-agent** refine the UI
  if the evaluation found UI gaps.
- Rerun the affected gates and return to Stage 4. After three rounds, stop and report what remains
  and why. By then the plan is usually the problem.

**STOP 3.** Report the before and after gap list.

## Stage 6: Security (suggested: Opus, high to max)
- Production, public, real user data or money: **security-agent** runs the full audit and writes
  `SECURITY_FINDINGS.md`. Critical and High findings are fixed and rechecked, or the user accepts
  the risk in writing, before shipping.
- Otherwise record that the audit was scoped out and why. Secrets hygiene still applies.

## Stage 7: Document (suggested: Sonnet, medium)
- **documentation-agent** refreshes the docs this change made wrong and updates
  `GAPS_AND_ISSUES.md` with what was left open.
- **context-agent** updates the affected graph pages so the next run starts from the truth.
- Write the final report from templates/final-report.md.

## Resume
Read `.agent/PROGRESS.md`, then the summaries, then check that the recorded state still matches
the code (`git status`, `git log`). Continue at the first incomplete stage without redoing
finished ones.

# Lead Engineer Workflow (HUMAN)

The operating manual for the **human Lead Engineer** driving the agent skill pack in
`.claude/skills/`. You are the conductor of the conductor: the agents do the work, you own the
model/effort slider, the gates, and the decision to move on.

Every prompt below is copy-paste ready. Replace `<angle-bracket>` placeholders.

**How to read a phase:** each one gives you `WHEN` → `MODEL` → `PROMPT` → `EXPECT` → `GATE`.
Do not pass a gate on vibes. If a gate fails, re-prompt in the same phase — never carry a
failed gate into the next phase.

---

## 0. Standing rules (apply to every phase)

1. **Context first, context last.** Every phase opens with a context-agent refresh and closes
   with a context-agent update. A stale `.context/` graph is worse than none — the agents will
   confidently build on wrong assumptions. This is non-negotiable and is written into every
   phase below.
2. **You own the model slider.** The agents cannot switch their own model. The pipeline has
   explicit `══ STOP ══` points that exist purely so you can switch. Switching is your job.
3. **One story at a time in Phase 3.** Parallel stories corrupt `.agent/PROGRESS.md` and produce
   merge pain. Finish, gate, close, then start the next.
4. **Evidence, not assertion.** When an agent says "done," the gate is: which file, and which
   command did you run that proves it. "It should work" is a failed gate.
5. **All client input enters through `inbox_00/`.** Never type a client requirement straight
   into a design doc or a story, and never let an agent read a client file from some path on
   your desktop. It lands in `inbox_00/`, goes through Phase 0, and comes out redacted and
   normalized. Mid-project changes included.
6. **Never commit client-identifying data.** Requirements live in git as `<Client>`/`<Product>`
   placeholders. Real names, contracts, pricing, and PII stay in `inbox_00/` (gitignored) and
   your tracker. This repo is a template — anything committed here gets cloned into every
   project you start from it, and git history is forever.
7. **Nothing is done until docs + context are updated.** Phase 3.6 is part of the work, not
   cleanup you do later.
8. **Know which repo you are in.** Services live under `submodules/` as git submodules — each
   its own repo with its own history, pinned by the root to an exact commit. Before any commit,
   confirm the repo (`git rev-parse --show-toplevel`). Commit inside the service first, then bump
   the pointer in the root. See [Working across submodules](#working-across-submodules).

### Model & effort quick reference

| Phase | Work | Model | Effort |
|---|---|---|---|
| 0 | Intake: read, normalize, redact, route | **Opus / Fable** | **High** |
| 1 | Requirements → product + design docs | **Opus / Fable** | **High** (Max for irreversible: data model, tenancy, public contracts) |
| 2 | EPIC + story decomposition | **Opus / Fable** | **High** |
| 3.1 | Plan a story | **Opus / Fable** | High |
| 3.2 | Implement | **Sonnet** | **Medium** (well-spec'd) → **High** (ambiguous) |
| 3.3–3.4 | QA + evaluate/fill loop | **Sonnet** exec / **Opus** eval | Medium → High |
| 3.5 | Security audit | **Opus** | High → **Max** |
| 3.6 | Docs + context | **Sonnet** | Medium |

Rule of thumb: **thinking = Opus, typing = Sonnet.** Anything irreversible goes to Max.

### Where artifacts land (convention this workflow establishes)

```
inbox_00/             LANDING ZONE — raw client input drops here (gitignored, never committed)
  └── _processed/     raw inputs after intake, kept locally for provenance
artifacts/product/    PRD.md · BRD.md · TRD.md
artifacts/design/     HLD_<system>.md · LLD_<component>.md · openapi.yaml · init.sql · ADR/
artifacts/epics/      EPIC-<n>.md · EPIC-<n>-STORY-<m>.md
artifacts/intake/     INTAKE-<date>.md — the redacted, normalized digest of each inbox batch
submodules/<svc>/     service and sub-repos, each its own git repo pinned to a commit
.context/             the linked knowledge graph (context-agent owns this; spans submodules)
.agent/               PROGRESS.md + summary/<stage>.md (coding-agent owns this; gitignored)
```

Everything flows **one way**: `inbox_00/` → `artifacts/intake/` → `artifacts/product/` →
`artifacts/design/` → `artifacts/epics/` → code. Nothing skips a step, and nothing raw from
`inbox_00/` is ever cited directly by a design doc — it gets normalized and redacted at intake
first.

---

# PHASE 0 — INTAKE (`inbox_00/`)

**WHEN:** anything arrives from the client — a requirement, rough notes, a call transcript, a
spreadsheet, a PDF, a screenshot, a scribbled voice-note transcript. It lands in `inbox_00/`
and nowhere else.
**MODEL:** Opus or Fable · **High** (raw client input is the highest-ambiguity material you will
ever handle; cheap models miss the buried requirement).

The point of this phase: **raw client material never enters the repo's knowledge base directly.**
It gets read, inventoried, normalized, redacted, and routed. `inbox_00/` is a staging area, not
storage.

> **`inbox_00/` contents are gitignored.** Client PDFs and spreadsheets contain names, pricing,
> and PII, and git history is forever. Drop files there freely — they stay on your machine. Only
> the redacted digest in `artifacts/intake/` gets committed.

### 0.1 — Drop the files

```
inbox_00/
  requirement-brief.pdf
  pricing-model.xlsx
  call-notes-2026-08-12.md
  whiteboard-photo.png
```

No naming ceremony required. Just get it in there.

### 0.2 — Inventory (know what you actually received)

```
Use the context-agent skill first to refresh .context/, then the documentation-agent skill.

Read EVERY file in inbox_00/ — including spreadsheets and PDFs, sheet by sheet and page by page.
Do not summarize from filenames.

Produce an inventory table: file · what it actually is · who it appears to be from · date ·
the requirements or decisions it contains · confidence (clear / ambiguous / unreadable).

Then tell me, before extracting anything:
- Which files contradict each other, and on what.
- Which files are stale (superseded by a newer file in the batch).
- What is referenced but MISSING (an appendix, a schema, a sheet that is mentioned but absent).
- Anything unreadable that I need to re-request from the client.

Do not extract requirements yet. I want to know what I am holding first.
```

**GATE 0.2**
- [ ] Every file in `inbox_00/` appears in the inventory
- [ ] Contradictions surfaced (these are client questions, ask them now)
- [ ] Missing referenced material re-requested before you build on a gap

### 0.3 — Extract, normalize, and redact

```
Use the documentation-agent skill, with system-design-agent for the technical reading.

From the inbox_00/ files you inventoried, produce artifacts/intake/INTAKE-<YYYY-MM-DD>.md:

1. Source manifest — each input file, its date, and what was taken from it. This is the
   provenance trail; every downstream claim must be traceable back through it.
2. Verbatim requirement extracts, grouped by theme, each tagged with its source file and
   location (page/sheet/cell/timestamp). Quote the client's own words — do not paraphrase away
   the nuance at this stage.
3. Structured data pulled out of spreadsheets as markdown tables (pricing tiers, volumes, SLAs,
   field lists). Keep the numbers exact.
4. Implied requirements — things the client clearly assumes but never stated. Mark each IMPLIED.
5. Contradictions and ambiguities, each phrased as a question I can send to the client as-is.
6. Out-of-scope signals — things the client mentioned but explicitly does not want.

REDACTION IS MANDATORY. In the committed digest, replace every real client name, person name,
company, email, phone number, endpoint, credential, account number, and address with a stable
placeholder (<Client>, <Partner>, <Contact-1>, <Endpoint-A>). Keep a mapping ONLY in
inbox_00/_processed/mapping.local.md, which stays out of git. Commercial figures: keep them if
they drive design (volumes, throughput, SLA targets); redact them if they are purely commercial
(rates, margins, contract value).

Flag anything you were unsure whether to redact rather than guessing.
```

**GATE 0.3**
- [ ] Every extracted requirement traces to a named source file and location
- [ ] IMPLIED items are marked as such — you are accepting them as assumptions
- [ ] **You have personally scanned the digest for un-redacted client data.** This is the last
      checkpoint before it enters git.

### 0.4 — Route and file

```
Use the coding-agent skill as orchestrator, invoking documentation-agent and context-agent.

Route the contents of artifacts/intake/INTAKE-<date>.md to where each piece belongs:
- Business context, stakeholders, success metrics, commercial constraints → the input set for
  artifacts/product/BRD.md
- User-facing behaviour, journeys, acceptance signals → the input set for artifacts/product/PRD.md
- Technical constraints, integrations, NFR figures, data requirements → the input set for
  artifacts/product/TRD.md
- Visual references, brand material, screenshots → artifacts/design/references/
- Anything that changes an existing committed artifact → tell me which artifact, which section,
  and what the delta is. Do NOT silently overwrite a signed-off document.

Then move the processed raw files to inbox_00/_processed/<YYYY-MM-DD>/ so inbox_00/ is empty
and ready for the next batch.

Finally, invoke context-agent: add the intake to the .context/ graph — link the requirements to
the domains and components they affect, stamp freshness — and run:
python .claude/skills/context-agent/tools/graph_check.py .context
```

**GATE — PHASE 0 EXIT**
- [ ] `inbox_00/` is empty (everything moved to `_processed/`)
- [ ] `artifacts/intake/INTAKE-<date>.md` is committed and fully redacted
- [ ] Deltas against already-signed-off artifacts are listed for your decision, not auto-applied
- [ ] Client questions from 0.2 and 0.3 have been sent
- [ ] `graph_check.py` passes

> **Re-entry:** this phase is not one-time. Every new batch from the client — mid-project scope
> changes especially — goes through `inbox_00/` again. A change that arrives mid-Phase-3 gets
> intaken here, and then you decide whether it amends the current story, becomes a new story, or
> waits for the next epic. It never gets typed straight into code.

---

# PHASE 1 — Client requirement → product & design docs

**WHEN:** Phase 0 has produced a redacted `artifacts/intake/INTAKE-<date>.md`. Before any
decomposition, before any code.
**MODEL:** Opus or Fable · **High** (raise to **Max** for step 1.3's irreversible decisions).

### 1.0 — Orient (always)

```
Use the context-agent skill. Build or refresh the .context/ graph for this repo.

I am starting a new requirement, not editing existing code, so I need the lay of the land:
what this repo currently is, what already exists that this requirement might touch or reuse,
the conventions in force, and anything in flight.

Give me the entry pages plus a 5-line orientation. If AGENT.md / README / ARCHITECTURE are
missing or stale, invoke documentation-agent to fix them first.
```

### 1.1 — Interrogate the requirement before designing anything

Do not skip this. Agents will happily design the wrong system beautifully.

```
Use the system-design-agent skill in requirements mode. Do NOT design yet.

Here is the raw requirement from the client:
---
<paste the raw requirement / brief / call notes, with client identifiers replaced by
<Client>, <Product>, <Partner>>
---

Extract and give me back:
1. Functional requirements (user actions), numbered.
2. Non-functional requirements with REAL numbers: availability target, latency p50/p95/p99,
   throughput, consistency per operation, durability, retention, compliance, cost ceiling.
   Where the client gave no number, state the assumption you would make and flag it.
3. A capacity estimate with the math shown: expected users → requests/day → avg RPS → PEAK RPS,
   read:write ratio, storage growth/year, cache working set.
4. What I should cut from v1, and why.
5. The AMBIGUITIES THAT ARE IRREVERSIBLE if guessed wrong (data model, tenancy, public
   contracts, sync vs async boundaries) — these are the only ones I will go back to the client
   with. List them as questions I can send as-is.

Do not proceed to design. I will answer the irreversible questions first.
```

**GATE 1.1**
- [ ] Every NFR has a number or an explicitly flagged assumption
- [ ] Capacity math is shown, not asserted
- [ ] You have a short list of client questions — **send them before continuing**

### 1.2 — Product docs (PRD, BRD, TRD)

```
Use the system-design-agent skill, with documentation-agent for structure and formatting.

Using the confirmed requirements and NFRs from the previous step (client answers are inline
below), produce three documents in artifacts/product/:

1. artifacts/product/BRD.md — Business Requirements: the business problem, stakeholders and their
   goals, success metrics with target values, scope/out-of-scope, commercial and regulatory
   constraints, assumptions, dependencies, risks with mitigations.
2. artifacts/product/PRD.md — Product Requirements: personas, user journeys end to end, the
   functional requirement catalogue (each with an ID, priority, and acceptance criteria in
   Given/When/Then), UX requirements, edge cases, explicit non-goals, open questions.
3. artifacts/product/TRD.md — Technical Requirements: the technical translation of the PRD — system
   capabilities, the NFR table with measurable targets, data requirements and retention,
   integration and interface requirements, security/compliance obligations, observability
   requirements, deployment targets and environments, technical constraints and assumptions.

Rules:
- Every functional requirement carries a stable ID (FR-001, ...) and every doc references those
  same IDs. Traceability matters more than prose.
- No client-identifying data: use <Client>, <Product>, <Partner> placeholders throughout.
- Mark anything you inferred rather than were told as ASSUMPTION so I can confirm it.
- Cross-link the three docs.

Client answers to the irreversible questions:
---
<paste answers>
---
```

**GATE 1.2**
- [ ] FR IDs are consistent across all three docs
- [ ] Every acceptance criterion is testable (a QA engineer could write a test from it)
- [ ] Every ASSUMPTION is one you actually accept — you are signing these off
- [ ] No real client names, endpoints, or credentials anywhere in the docs

### 1.3 — Design docs (HLD, LLD, openapi.yaml, init.sql)

```
Use the system-design-agent skill. Read artifacts/product/*.md first — they are the input.

Produce, in artifacts/design/:

1. HLD_<system>.md — overview, FRs/NFRs restated with the capacity numbers, a Mermaid component
   diagram with every box justified (delete boxes you cannot justify), component
   responsibilities, 2-3 critical-path narratives, ADRs for each key decision, the scaling
   ladder with the trigger for each rung, and cross-cutting concerns (failure modes,
   security, observability, cost).
2. LLD_<component>.md per major component — full data model with real DDL, indexes justified by
   the actual query patterns, access patterns listed with the index each uses, internal module
   structure (ports/adapters), concurrency model and isolation levels, Mermaid sequence diagrams
   including error and timeout paths, failure handling (retries, backoff, timeouts, idempotency,
   breakers, degradation), invariants and how each is enforced, config/tunables with defaults.
3. openapi.yaml — OpenAPI 3.1, contract-first, the SOURCE that generated types will come from.
   Reusable schemas with strict typing and explicit required fields, a consistent error envelope
   with documented codes, security schemes applied per operation, cursor pagination, filtering
   and sorting, Idempotency-Key on any money or side-effecting path, versioning, and examples.
   It must lint clean.
4. init.sql — the runnable schema derived from the LLD data model: tables, types, constraints,
   indexes, and seed/reference data. It must apply cleanly against an empty database. Include a
   comment above each index naming the query pattern that justifies it.

Doctrine to hold to:
- Right-size ruthlessly. For every component ask "what requirement forces this?" If the answer
  is "scale someday," cut it and record the trigger that would bring it back.
- Every fork gets an ADR: decision, context with numbers, options with tradeoffs, choice and
  why, reversibility (Type 1/2), and the measured condition that would make us revisit.
- Get the IRREVERSIBLE axes right for the target scale now: tenancy model, primary keys,
  bounded-context boundaries, public contracts. Escalate effort on those.

Also decide the REPO TOPOLOGY and record it as an ADR: which components stay in the root repo
and which become their own service repo under submodules/. Apply the same right-sizing rule —
a separate repo needs a forcing function (independent deploy cadence, independent scaling,
separate ownership, or a fault boundary), not a preference. For each service you do split out,
name the contract it is reached through (an openapi.yaml operation set or an event schema),
because that contract is now the only supported way in.
```

> For step 1.3, if the system involves tenancy, a new primary datastore, or a public contract,
> **raise effort to Max**. These are one-way doors.

### 1.4 — UI design spec (only if there is a user-facing surface)

```
Use the design-agent skill. Read artifacts/product/PRD.md for the personas and journeys.

Produce artifacts/design/design-spec.md covering: SUBJECT (product, audience, this surface's single
job), MOBILE (375px layout first, content priority, nav pattern), PALETTE (4-6 named tokens with
a real-world origin, not a default), TYPE, LAYOUT (ASCII wireframe mobile then desktop),
SIGNATURE (the one element this surface is remembered by), MOTION (named concept and tokens, or
"none" with justification), STATES (loading/empty/error/partial/ideal), COPY (real interface
copy, no lorem), TOKENS, and A11Y/UX.

Run the anti-default prove-it gate before you hand it to me: would a generic prompt have
produced this? If yes, redo it grounded in the subject.
```

### 1.5 — Pre-code threat model (if the system touches auth, payments, PII, or external input)

```
Use the security-agent skill in pre-code threat-model mode.

Read artifacts/product/TRD.md and artifacts/design/*. Produce artifacts/design/SECURITY_REQUIREMENTS.md:
the trust boundaries, the threat model over the designed architecture, and a numbered list of
security requirements each phrased as a testable control.

These become mandatory checkboxes in every story's scope contract, so write them as things a
reviewer can verify, not as principles.
```

### 1.6 — Close the phase

```
Use the context-agent skill. Update the .context/ graph with everything produced in
artifacts/product/ and artifacts/design/: new pages for the domains, components, and decisions, with
backlinks and freshness stamps. Then run: python .claude/skills/context-agent/tools/graph_check.py .context
```

**GATE — PHASE 1 EXIT**
- [ ] `init.sql` actually applies to an empty DB (you ran it)
- [ ] `openapi.yaml` lints clean (you ran the linter)
- [ ] Every ADR names a rejected alternative — if not, no real decision was made
- [ ] The design covers the FR IDs from the PRD, all of them
- [ ] `graph_check.py` passes
- [ ] **You have read the HLD yourself.** You are accountable for this architecture.

---

# PHASE 2 — Requirements → EPICs and Stories

**WHEN:** Phase 1 gates are green.
**MODEL:** Opus or Fable · **High**. This is the phase people under-invest in, and it is the one
that determines whether Phase 3 runs smoothly or thrashes.

### 2.0 — Orient (always)

```
Use the context-agent skill. Refresh .context/ and give me the entry pages for the product and
design docs I am about to decompose.
```

### 2.1 — Cut the EPICs

```
Use the system-design-agent skill together with the coding-agent skill's planning discipline.

Read artifacts/product/*.md and artifacts/design/*. Decompose the work into EPICs and write each to
artifacts/epics/EPIC-<n>.md.

Rules for the cut:
- An EPIC is a VERTICAL slice that delivers standalone user or business value. Never cut epics
  by layer ("the database epic", "the frontend epic") — that guarantees nothing works until
  everything works.
- Order epics by dependency and by risk: the epic that most threatens the architecture goes
  first, so we learn early.
- Every FR ID from the PRD lands in exactly one epic. Show me the coverage table proving it,
  and flag any FR that landed nowhere.

Each EPIC-<n>.md contains: objective, the business value in one line, the FR IDs covered, the
intent (what "correct" means beyond the code running), architectural context with links to the
relevant HLD/LLD sections, dependencies on other epics, the story list, out-of-scope, risks,
and the epic-level definition of done.
```

**GATE 2.1**
- [ ] FR coverage table accounts for every FR ID
- [ ] Each epic is a vertical slice, not a layer
- [ ] Epic ordering front-loads architectural risk

### 2.2 — Write the stories (the important one)

A story in this workflow is a **complete handover package**. If an implementation agent needs to
ask a question, the story was written badly.

```
Use the coding-agent skill's planning discipline, pulling in system-design-agent, backend-agent,
frontend-agent, design-agent, and security-agent for their sections as relevant.

For EPIC-<n>, write each story to artifacts/epics/EPIC-<n>-STORY-<m>.md using EXACTLY this structure:

# STORY <EPIC-n>-<m>: <title>

## User story
As a <persona>, I want <capability>, so that <value>.

## Intent (why this exists)
What problem this actually solves; what "correct" means beyond passing the literal spec; what
would make this a failure even if every acceptance criterion passes.

## Acceptance criteria
Given/When/Then, numbered, each independently testable. Include the unhappy paths.

## Scope contract
Objective. Intent + invariants. Skills to invoke per stage. Phases with per-deliverable
checkboxes (each the smallest verifiable behavior). Out of scope. Verification per phase.
Ambiguities with the assumption taken. Estimated risk.
Deployment intent: local | internal | PRODUCTION/PUBLIC

## Target repo
Which repo this story lands in: the root, or submodules/<service>. If it spans more than one,
list them in the order they must ship (provider first, consumer second, pointer bumps last) and
say what the intermediate state looks like — the system must stay working between commits.

## Design references
Exact links: the HLD section, the LLD section, the openapi.yaml operation IDs, the init.sql
tables, the design-spec surface. Link precisely — not "see the HLD."

## Technical approach
The files to create or modify with their paths. The interfaces/ports involved. The data access
patterns and the indexes they use. The error handling and idempotency requirements. The
concurrency concerns.

## Code snippets
Real, concrete starting points — not pseudocode: the handler or component signature, the
domain type definitions, the SQL migration, the interface being implemented, the error envelope.
These are the shapes the implementation must match, drawn from the LLD and openapi.yaml.

## Test plan
What qa-agent must produce: the unit cases, the API/contract assertions against openapi.yaml,
the integration paths, and the E2E journey if user-facing. Name the critical-path test that
must fail loudly if this story regresses.

## Security requirements
The applicable numbered controls from SECURITY_REQUIREMENTS.md, as checkboxes.

## Definition of done
Every checkbox implemented (not stubbed), tests green, docs updated, context graph updated.

## IMPLEMENTATION PROMPT
A single fenced block I can paste verbatim into a fresh Sonnet session to build this story.
It must be self-contained: name the skill to invoke, the story file path, the design docs to
read, the phases, the verification commands to run, and the done gate. Assume the agent has no
memory of this conversation.

Sizing rule: a story is one focused session of work. If it needs more than ~5 deliverable
checkboxes or touches more than one bounded context, split it and say so.
```

### 2.3 — Adversarial review of your own stories

Cheap, and it catches the expensive problems.

```
Review the stories in artifacts/epics/ that you just wrote, adversarially. For each one:
- Could an implementation agent with NO other context build this correctly from the story
  alone? Name specifically what is missing.
- Is any acceptance criterion untestable as written?
- Does any story secretly depend on another story that is not listed as a dependency?
- Does any story's code snippet contradict openapi.yaml, the LLD, or init.sql?
- Which story is most likely to blow its estimate, and why?

Give me the gap list with the fix for each. Then apply the fixes.
```

### 2.4 — Close the phase

```
Use the context-agent skill. Add the epic and story structure to the .context/ graph, link the
stories to the components and domains they touch, and refresh backlinks and stamps. Run
graph_check.py.
```

**GATE — PHASE 2 EXIT**
- [ ] Every story has a self-contained IMPLEMENTATION PROMPT
- [ ] Every story's snippets match `openapi.yaml` / LLD / `init.sql`
- [ ] Story dependencies form a DAG (no cycles) and the build order is written down
- [ ] The adversarial review ran and its gaps are closed
- [ ] `graph_check.py` passes

---

# PHASE 3 — Implementation, one story at a time

**WHEN:** Phase 2 gates are green. **Take exactly one story.** Do not start the next until this
one closes.
**MODEL:** starts on **Opus/Fable High** for planning, then **Sonnet Medium→High** for the build.
The `coding-agent` pipeline will STOP and hand control back to you at each switch point — that
is your cue, take it.

> The `coding-agent` skill already orchestrates context → plan → execute → evaluate → fill gaps →
> security → document internally. You are not replacing it. You are driving its STOP points,
> switching the model, and holding its gates honest.

### 3.0 — Start the session (Opus/Fable · High)

```
Use the context-agent skill. Refresh .context/ and give me the entry pages relevant to
artifacts/epics/EPIC-<n>-STORY-<m>.md — the components, flows, and decisions this story touches.
Flag anything in flight that could conflict.

If this story targets a service under submodules/, include that submodule in the refresh: read
its AGENT.md and its own conventions, and tell me the contract boundary between it and anything
it talks to. Also report `git submodule status` and flag any submodule with uncommitted work
before we start.
```

### 3.1 — Plan (Opus/Fable · High)

```
Use the coding-agent skill. Run the pipeline for this story:

Story: artifacts/epics/EPIC-<n>-STORY-<m>.md

Run Stage 1 (context) and Stage 2 (plan) only, then STOP.

In Stage 2: capture the intent, write the live SCOPE CONTRACT to .agent/PROGRESS.md, invoke
system-design-agent for any architecture the story leaves open, invoke security-agent pre-code
if this story touches auth/secrets/crypto/payments/PII/external input, and invoke design-agent
if it has meaningful UI.

Reconcile the checkbox count against the story's acceptance criteria and tell me explicitly if
the story missed scope.

Then STOP at STOP 1 and present the plan. Do not write implementation code.
```

**GATE 3.1 — read the plan yourself**
- [ ] The phases are vertical slices, each independently verifiable
- [ ] Every acceptance criterion maps to at least one checkbox
- [ ] The assumptions listed are ones you accept
- [ ] Deployment intent is set correctly (it drives whether the security audit runs)
- [ ] Nothing invented that the story did not ask for

**→ NOW SWITCH THE MODEL: Opus/Fable → Sonnet (Medium if the plan is tight, High if ambiguous).**

### 3.2 — Execute (Sonnet · Medium→High)

```
Continue. Run Stage 3 (execute).

Build the phases in order, depth-first. Finish each deliverable fully — implementation, error
handling, and its tests — before starting the next. A working vertical slice beats horizontal
stubs.

Invoke backend-agent for services/APIs/data/jobs, frontend-agent for UI against the design spec,
and qa-agent for each phase's tests.

At each phase DONE GATE: confirm every checkbox is implemented and not stubbed, the intent
invariants hold, it compiles and typechecks (run it), the verification criteria pass (run them),
qa-agent's phase tests are green (run them), and the grep audit for TODO/stub/mock/hardcoded is
clean. Paste the actual command output — do not assert it.

Report a one-line gate status per phase and pause between phases for me to continue.
```

**Watch for, and reject immediately:**
- A phase marked done with no command output pasted
- `TODO`, stubs, mocks, or hardcoded values in delivered code
- Scope that appeared out of nowhere (delete it — it was not planned)
- Tests written to pass rather than to catch regressions

### 3.3 — QA verdict (Sonnet High, or Opus for the evaluation)

```
Continue to Stage 4 (evaluate vs scope).

Re-open the scope contract. For each deliverable and each intent invariant: is it genuinely
done, backed by code you can point to AND verification you ran in THIS session? Re-read the
original story for anything the contract missed.

Then invoke qa-agent for the ship/don't-ship verdict on the FINAL state: run the full suite,
confirm every critical journey has a test that would fail loudly if broken, and surface the
coverage gaps.

Produce the GAP LIST with evidence per gap. A red suite or a missing critical-path test is a
GAP, not a pass. If the list is empty, prove it rather than assert it.
```

### 3.4 — The feedback loop: gaps → plan → rebuild → re-evaluate

This is the loop the user asked for, and it is where quality actually comes from. Iterate until
the gap list is genuinely empty. **Cap it at 2–3 iterations** — past that you have a planning
problem, not an implementation problem, so go back to the story and fix it there.

```
Run Stage 5 (fill gaps), then loop back to Stage 4.

For each gap in the list: take it back to the PLAN — does this gap exist because the code was
wrong, or because the plan was wrong? Say which, for each gap.
- Plan was wrong: revise the scope contract in .agent/PROGRESS.md first, then implement to the
  revised plan.
- Code was wrong: fix it against the existing plan.

Invoke backend-agent / frontend-agent to close them, and design-agent + frontend-agent to refine
the UI (motion actually runs, mobile-first, a11y and performance floors, all states present).

Re-run the affected DONE GATEs, then re-evaluate against the full scope contract. Show me the
before/after gap list each iteration.

If gaps remain after 3 iterations, STOP and checkpoint honestly — tell me what is unresolved and
why. Do not spin, and do not quietly narrow the scope.
```

**GATE 3.4**
- [ ] Gap list is empty, with evidence — or explicitly checkpointed with reasons
- [ ] Each gap was classified plan-wrong vs code-wrong (this is how the plan improves)
- [ ] Full test suite green, output pasted
- [ ] Critical-path test exists and you understand what it protects

**→ SWITCH THE MODEL: Sonnet → Opus/Fable (High→Max) for security.**

### 3.5 — Security audit (Opus · High→Max)

Run this whenever the story ships to production or public, or touches real user data or money.
If you skip it, write down why.

```
Continue to Stage 6 (security).

Invoke the security-agent skill for a full audit of what this story built. The pre-code threat
model from Stage 2 is the baseline — this is the verification pass against the real code.

Cover: authn/authz on every new path, input validation and injection, secrets handling, crypto
usage, data exposure in responses and logs, IDOR and multi-tenancy isolation, rate limiting,
dependency CVEs, and the CI/CD and infra surface if this story touched it.

Produce SECURITY_FINDINGS.md with severity ratings. Fix every Critical and High — that is a ship
gate — and re-verify each fix. List Medium/Low with a recommendation so I can triage.
```

**GATE 3.5**
- [ ] Zero Critical/High open, or explicitly ACCEPTED-RISK **by you, in writing**
- [ ] Each fix re-verified, not just applied
- [ ] Every control from `SECURITY_REQUIREMENTS.md` that applies is confirmed present

### 3.6 — Document and update context (Sonnet · Medium)

The story is not done until this runs.

```
Continue to Stage 7 (document and update context).

1. Invoke documentation-agent: refresh AGENT.md, README, and ARCHITECTURE for what changed;
   update GAPS_AND_ISSUES with anything this story deliberately left open.
2. Invoke context-agent: update the .context/ graph — new and changed pages, backlinks,
   freshness stamps — so the next story starts from truth. Run graph_check.py.
3. Update artifacts/epics/EPIC-<n>-STORY-<m>.md: tick the definition of done, and record any
   deviation from the story as written.
4. Write the final report: STATUS (COMPLETE/PARTIAL/BLOCKED), INTENT MET, DONE with evidence,
   NOT DONE with reasons (include this section even if it says "none"), DEVIATIONS, SKILLS
   invoked with outcomes, SECURITY (audited? findings? fixed?), and NEXT.
```

**GATE 3.6 — STORY EXIT**
- [ ] Final report status is COMPLETE, or PARTIAL and you accept the remainder
- [ ] Docs reflect reality (spot-check one claim against the code)
- [ ] `graph_check.py` passes
- [ ] `.agent/` and other runtime state are not staged for commit
- [ ] Committed on a branch, message in imperative mood, no agent attribution trailers
      (see [AGENTS.md](AGENTS.md))
- [ ] If a submodule was touched: committed **and pushed** inside the service, pointer bumped in
      the root, and `git submodule status` is clean — no dirty pointers

**→ Story closed. Return to 3.0 with the next story.**

---

# PHASE 4 — Epic close-out

**WHEN:** every story in an epic has exited 3.6.
**MODEL:** Opus/Fable · High.

```
Use the context-agent skill first to refresh .context/, then the coding-agent skill's evaluation
discipline.

EPIC-<n> is complete on paper. Verify that against reality:
1. Every FR ID claimed by this epic — point to the code that implements it and the test that
   protects it.
2. Run the full suite and any E2E journeys for this epic. Paste the output.
3. Integration risk: what did these stories break in each other that per-story testing would
   not have caught? Check the seams specifically.
4. Drift: where does the built system now differ from HLD/LLD/openapi.yaml/init.sql? For each
   difference, tell me whether the code or the doc is wrong — then fix whichever it is.
5. If this epic spanned submodules: confirm every service is committed and pushed, every root
   pointer is bumped to a pushed commit, and `git submodule status` is clean. Then verify a
   fresh `git clone --recurse-submodules` of the root actually builds — the pinned combination
   is the deliverable, not the individual repos.
6. What did we learn that should change how the remaining epics are written?

Then invoke documentation-agent for the epic-level docs refresh and context-agent for the graph
update, and give me an honest epic report.
```

**GATE — EPIC EXIT**
- [ ] FR coverage verified against code and tests, not against checkboxes
- [ ] Design docs and the built system agree (or the delta is deliberate and recorded)
- [ ] Cross-story integration explicitly tested
- [ ] If submodules were touched: all pointers bumped to pushed commits, and a fresh
      `git clone --recurse-submodules` builds
- [ ] Lessons fed back into the remaining stories

---

## Working across submodules

Services live under `submodules/` as git submodules. The root repo holds the workflow, the
artifacts, and the skill pack, and pins each service to an exact commit — so one root commit
reproduces one working combination of services.

The thing that causes every submodule problem: **the root tracks a pointer, not a copy.** Work
you do inside a service is invisible to the root until you commit the pointer bump.

### Before starting a story that touches a service

```
Use the context-agent skill.

Report `git submodule status` and, for the service this story targets:
- which branch it is on (a fresh submodule checkout is on a DETACHED HEAD — say so if it is)
- whether it has uncommitted work
- its AGENT.md conventions, which override the root's inside its own tree
- the contract (openapi.yaml operations / event schemas) through which it is reached

Do not begin work until the submodule is on a branch and clean.
```

### The commit order (not optional)

```bash
cd submodules/<service>
git checkout main && git pull        # land on a branch — never work on detached HEAD
# ... implement, test, commit ...
git push                             # PUSH before bumping the pointer

cd ../..
git add submodules/<service>         # records the new pointer
git commit -m "Bump <service> to <short-sha>"
```

A pointer bumped to an unpushed commit clones as a broken repo for everyone else. Push first,
every time.

### Stories that span repos

Provider first, consumer second, pointer bumps last — and the system stays working between each
step. In practice that means additive changes ship before the code that depends on them:

1. Add the new field/endpoint/event to the provider, backward-compatible. Commit, push, bump.
2. Consume it. Commit, push, bump.
3. Only after every consumer has moved: remove the old path. Commit, push, bump.

If a story cannot be sequenced this way, it is one story doing two jobs — split it in Phase 2.

### Rules

- **Never stage a submodule pointer to silence a status line.** `modified (new commits)` or
  `modified (untracked content)` in the root means unresolved work. Resolve it deliberately.
- **Never run a destructive git operation across the boundary.** `submodule update --force`,
  `reset --hard`, `clean -fdx` can discard uncommitted work in a repo you weren't looking at.
- **Contracts cross the boundary; code does not.** Reaching into another service's internals is
  a design failure — take it back to `system-design-agent`.
- **The context graph spans submodules.** If `.context/` only maps the root, agents working in a
  service are flying blind. Include services in the Phase 3.0 refresh.

---

## Anti-patterns (things that will bite you)

| Symptom | Real cause | Fix |
|---|---|---|
| A requirement surfaces late that "was always in the brief" | The PDF/xlsx was skimmed, not read sheet-by-sheet | Phase 0.2 inventory, at High effort, every batch |
| Client name or pricing found in git history | Raw input committed instead of staged in `inbox_00/` | `inbox_00/` is gitignored; only the redacted digest ships |
| Design doc cites "the client's spreadsheet" | Intake was skipped; raw material leaked downstream | Every claim traces to `artifacts/intake/INTAKE-<date>.md` |
| Agent declares done, feature is half-built | Gate accepted an assertion instead of output | Demand pasted command output at every gate |
| Phase 3 thrashes on one story | The story was under-specified in Phase 2 | Go back to Phase 2 for that story; don't grind in 3 |
| Design docs drift from code | Phase 3.6 skipped when time was short | 3.6 is part of the story, never optional |
| Clone is broken for everyone else | Pointer bumped to a commit that was never pushed | Push inside the service, *then* bump |
| Work in a service vanished | Committed on a detached HEAD in the submodule | Check out a branch before touching a submodule |
| Agents contradict each other | `.context/` graph is stale | Run context-agent at 3.0 of every story |
| Same bug returns later | Fixed without a failing test first | qa-agent reproduces with a failing test, then fix |
| Scope quietly grew | No one reconciled the contract against the story | Reconcile checkbox count at 3.1, every time |
| Everything runs on one model | STOP points ignored | The STOPs are for you — switch |

## Session hygiene

- Fresh session mid-story? `.agent/PROGRESS.md` holds the live contract and the current stage;
  `.agent/summary/*.md` hold per-stage summaries. Tell the agent to read PROGRESS and resume at
  the incomplete stage — never re-derive.
- Long build running low on budget: checkpoint at a clean phase boundary. A partial story with
  an honest report beats a "complete" story that compressed quality to look finished.
- Added or removed a skill? Update `.claude/skills/_shared/ROSTER.md` and run
  `python .claude/skills/_shared/tools/roster_check.py`.

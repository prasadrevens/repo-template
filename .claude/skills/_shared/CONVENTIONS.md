# _shared/CONVENTIONS.md — cross-skill conventions (every skill references this)

## 1. WHAT A SKILL IS (in this pack)
A skill is a **folder** with a lean `SKILL.md` router plus, as needed: `knowledge/` (deep
how-to loaded on demand), `references/` (checklists/tables), `templates/` (artifacts to emit),
`tools/` (scripts). SKILL.md stays small (progressive disclosure) and links to the rest so the
model loads depth only when the task needs it. Frontmatter: `name` and `description`. The
description says what the skill does, when to use it and which neighbor to use instead, in third
person and under 1,024 characters. It is the only part seen before the skill loads.

## 2. SKILL-CALLS-SKILL (the invocation contract)
Skills cooperate. "Invoke skill X" means: **read `skills/x/SKILL.md` and apply its rules for
that sub-task**, loading its knowledge/ files as needed. The **coding-agent** is the conductor;
others are specialists it (or the user) calls. When a specialist governs a sub-task, it owns
that part's quality; the caller stays accountable for the whole. The full roster (every skill +
kind + which stage invokes it) is `_shared/ROSTER.md` — the single source of truth; keep it in
sync with `_shared/tools/roster_check.py`.

Conventions when invoking:
- Announce the hand-off in one line ("Invoking backend-agent for the API layer").
- Pass the relevant slice of context + the scope contract item(s) it must satisfy.
- Record the invocation + outcome in the progress file (§4).
- On conflict, the pack precedence is: **security > correctness/scope > architecture >
  craft/aesthetics > convenience**. Surface conflicts, don't silently resolve.

## 3. MODEL & EFFORT ROUTING (pipeline STOP points let the user switch model)
| Stage | Model | Effort |
|---|---|---|
| Context build, planning, evaluation-vs-scope, security design, hard architecture | **Opus** (or Fable) | High → Max for irreversible/security |
| Execution against a good plan/spec | **Sonnet** | Medium (well-spec'd) → High (ambiguous) |
| Long multi-hour agentic runs, big refactors | Opus/Sonnet | **xhigh** |
| Trivial edits, formatting, subagents | any | Low |
The orchestrator (coding-agent) inserts explicit **STOP** points where the user may switch
model before continuing (e.g. Opus→Sonnet after planning). This table is the one place the pack
recommends models; a skill can't switch its own.

## 4. PROGRESS & FALLBACK FILES (full pipeline runs)
A full coding-agent pipeline run persists state so a fresh session can resume. Smaller work skips
these files:
- `.agent/PROGRESS.md` — live scope contract with checkboxes, session log, decisions, gotchas,
  skills invoked + outcomes. Updated at every phase/gate.
- `.agent/summary/<stage>.md` — a short summary artifact per pipeline stage (context, plan,
  build, eval, security, docs) for fallback + quick re-orientation.
- Stage artifacts land in their skill's target location (e.g. context graph in `.context/`,
  HLD in `docs/`). PROGRESS links to them.
Honesty rule (all skills): never report done while a scope item is open; report PARTIAL truly
and ask to continue rather than compress. Evidence at every gate (run it, paste result).

## 5. GENERIC + PORTABLE
Skills contain **no project specifics**. Repo/person/company facts live in the repo's agent file
(or the context graph). Where the pack says `AGENT.md`, it means the one the repo has: `AGENTS.md`,
`AGENT.md` or `CLAUDE.md`. If there is none, create `AGENTS.md`, which tools load by default. A skill reads those at runtime and adapts. This is what
makes the pack reusable across projects and across Claude Code / Codex / claude.ai.

## 6. SELF-EVALUATION (every executor skill ends with one)
Each executor (design, frontend, backend, qa, docs) ends with a self-review checklist gating
"done." The orchestrator adds an independent **evaluate-vs-scope** pass and iterates a
feedback loop until gaps close. Self-review is done in reasoning; the user sees the confident
result + an honest gap list.

## 7. ARTIFACT & FILE RULES
Prose docs: markdown, minimal formatting, evidence-linked. Code: match repo conventions,
contract-first where APIs exist. Redact secrets/PII everywhere. Stamp generated context/docs
with `last-verified: <date> @ <commit>`.

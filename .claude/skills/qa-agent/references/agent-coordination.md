# Agent Coordination — QA as one agent in a team of agents

The QA agent rarely works alone. It's the safety net for a **coding agent**, it turns a **security
agent's** findings into permanent tests, and it needs the **frontend** and **backend** agents for
stable selectors and API contracts. This is the protocol for working with them cleanly — who owns
what, what to ask for, what to hand back — so responsibilities don't blur or duplicate.

## The core ownership split

QA owns: the **test strategy, the harness, the assertions, and the verdict** ("does this ship?").
QA does **not** own the production code or the fixes — it specifies *what correct looks like* and
the owning agent implements. This division is what keeps QA objective: the agent that writes the
code shouldn't be the sole judge of whether it's correct.

## Discovery (Stage 0)

Build `state.skill_registry` by checking, in order: the environment `available_skills` list, then
repo-local skill folders (`skills/`, `.claude/skills/`, `agents/`, `.qa/skills/`). Record for each
capability — `coding`, `security`, `frontend`, `backend`, `domain` — the skill/agent found or
`null`.

**The delegation pattern**, applied at every stage that names a delegate:
1. Capability present in the registry → `view` its SKILL.md and follow it for that piece of work,
   then return to the QA pipeline.
2. Absent → use QA's built-in fallback (the references cover every level) and note in the run
   report that a dedicated agent would sharpen future runs.

Never block the pipeline because a specialized agent is missing — the fallbacks ship real work.

## Working with the Coding agent

The most frequent relationship, in **both directions**.

**QA invoked BY the coding agent (pipeline mode — see `references/pipeline-and-state.md`):** the
coding agent makes a change and calls QA to verify it. QA selects the right tier for the diff,
runs it, and returns a **verdict** — pass, or the *minimal failing test + root cause + file:line*.
The coding agent fixes from that verdict. This is the contract that makes QA a real safety net:
change → QA runs the right tests → ship / don't-ship + why.

**QA delegating TO the coding agent (fix loop — Stage 5):** when a test finds a bug, QA does **not**
silently patch production code. It hands the coding agent: the failing repro test, the root-cause
analysis, and a clear statement of the expected correct behavior. The coding agent implements the
fix; QA re-runs to green and keeps the repro test forever.

- **Request from coding:** the fix for a specific failing test; implementation of code under test.
- **Provide to coding:** the reproducing test, root cause, expected behavior, and the pass/fail
  verdict.
- **Boundary:** QA writes *tests*; the coding agent writes *product code and fixes*. When they're
  the same agent session, keep the discipline anyway — write the failing test first, then fix.

## Working with the Security agent

QA and security are complementary: security thinks like an attacker (threat model, attack vectors);
QA makes defenses **permanent and automated** (regression tests, scanners in CI). See
`references/security-testing.md` for the full picture and the defensive-scope line.

- **Request from security:** the threat model, the vulnerability classes that matter for this app/
  domain, prioritized findings, and which attack surfaces need the most test coverage.
- **Provide to security:** a permanent regression test for every finding (so fixed vulns can't
  return), the authz/authn + safe-input-handling test coverage, and the scanner suite (SCA/SAST/
  DAST/secrets) wired into CI with severity gates.
- **Boundary:** the security agent owns threat modeling and any offensive/attack-vector work in a
  sanctioned process; QA owns building the test infra and writing defensive assertions. The coding
  agent implements the actual security fixes.

## Working with the Frontend agent

E2E flakiness is mostly a selector problem, and the frontend agent is the fix.

- **Request from frontend:** stable, semantic markup and `data-testid` hooks on the elements E2E
  must target; a programmatic login/seed path so tests don't set up state by clicking the UI;
  component structure so component tests target the right seams.
- **Provide to frontend:** the list of elements lacking stable selectors, accessibility violations
  the E2E run surfaced, and any journey that can't be made deterministic (usually a state-isolation
  or backend-timing gap).
- **Boundary:** QA writes the component/E2E tests and owns the assertions; the frontend agent owns
  the components and adds the test hooks.

## Working with the Backend agent

API/contract and integration tests need the backend's contracts and data hooks.

- **Request from backend:** the OpenAPI/proto/GraphQL schema, the endpoint list with auth/role
  requirements, error-code semantics, and a seeding hook for test data.
- **Provide to backend:** contract tests (so a breaking change fails the backend's own CI),
  endpoints lacking documented error handling, schema/response mismatches, and integration bugs
  found against the real DB.
- **Boundary:** QA writes the API/integration/contract tests; the backend agent owns the services
  and the schema.

## Working with Domain agents

For a specialized product (telecom, healthcare, fintech, industrial control, etc.),
a domain agent sharpens *what* to test: the domain-specific edge cases, correctness invariants, and
compliance constraints a generalist would miss (e.g. protocol conformance, cryptographic
correctness, regulatory data-handling). `view` the domain skill in Stage 1 to enrich the risk
ranking and case derivation, then test accordingly.

## Handoff hygiene (applies to all)

- **Hand back signal, not noise.** A verdict + minimal repro + root cause, not a raw log dump. The
  receiving agent should be able to act without re-deriving what you already know.
- **One reproducing test per bug**, kept forever. That test is the durable artifact of the
  collaboration — it outlives the conversation and prevents the regression from returning.
- **Record every delegation** (what was asked, of whom, and the outcome) in the run report, so a
  later run — or a human — can see how the agents divided the work.

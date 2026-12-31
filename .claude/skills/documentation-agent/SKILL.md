---
name: documentation-agent
description: >
  Writes and refreshes a repository's reference docs from evidence in the code: the agent file
  (AGENTS.md, AGENT.md or CLAUDE.md), README, ARCHITECTURE and a prioritized GAPS_AND_ISSUES
  audit. Also plans dashboards of code, metrics or docs. Use when the user wants a repo documented
  or its docs updated after a change, asks what state a project is in or what is broken or
  missing, needs client or product documents structured, or asks for a dashboard. For a linked
  knowledge graph in .context/, use context-agent.
---

# Reference documentation

Agents and people act on these docs without checking them, so a wrong line costs more than a
missing one. Write only what you read in a file or saw a command print in this session. Mark
anything else `UNVERIFIED`.

## Which docs

| File | Purpose |
|---|---|
| Agent file | What an agent needs before touching the code: commands that work, map, conventions with example paths, environment, danger zones, known issues. Under 300 lines. |
| `README.md` | For people: what it is, quickstart, links |
| `ARCHITECTURE.md` | Diagram, data model, traced flows, deployment |
| `GAPS_AND_ISSUES.md` | Findings ranked P0 to P3, each with evidence and an action |

Use the agent file the repo already has, whether that is `AGENTS.md`, `AGENT.md` or `CLAUDE.md`.
If there is none, create `AGENTS.md`, which coding tools load by default. If a tool needs a second name, make it a pointer; two copies
drift. Create only files that will be read: a small repo may need just a README and an agent file.

## Documenting

1. **Run the commands** before writing them down: install, build, typecheck, lint, test. Record
   what happened, including failures. If running one is unsafe or impossible here, mark it
   `UNVERIFIED`.
2. **Trace** one real request end to end, and one background flow if there is one.
3. **Take conventions from code**, three to five files per area, and cite an example path. Leave
   out what any developer would assume.
4. **Warn about danger zones**: migrations, auth, payments, production data. Include the backup and
   rollback rule.
5. **Merge into existing docs.** Correct what is wrong and keep what people wrote. Say what you
   removed and why.
6. **Stamp** generated docs `last-verified: <date> @ <commit>`.

After a change, update only what the change made wrong: diff since the last stamp, check those
claims, fix them, restamp.

## Finding gaps
Report every gap you find and rank it: P0 broken now, P1 missing or false setup and docs, P2 risks
and smells, P3 hygiene. One line each: `[P1] area: finding. Evidence: file:line or command output.
Action: ...`. Check for a gap before asserting it: "no tests" needs a search that found none.
Taxonomy: [knowledge/documentation.md](knowledge/documentation.md).

## Product and intake documents
When working from source material, trace each requirement to its file and location, quote the
source where wording matters, and mark inferences IMPLIED or ASSUMPTION. Follow the repo's
redaction rules. Raise contradictions as questions; don't resolve them silently.

## Dashboards
Build one only when a picture answers the question better than a paragraph. This skill owns the
data: which panels, where each number comes from, what it means. **design-agent** decides the look
and **frontend-agent** builds it. Every number must reconcile with its source, estimates are
labeled, and secrets and personal data stay out. Flow:
[knowledge/dashboards.md](knowledge/dashboards.md).

## Done
Check [references/self-review.md](references/self-review.md). Report the files created or changed,
the top P0 and P1 findings, what you couldn't verify, and what you didn't cover. Agent file
starting point: [templates/AGENT.md](templates/AGENT.md). In a pipeline run, also write
`.agent/summary/docs.md`.

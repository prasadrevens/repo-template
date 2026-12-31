# dev-repo-template

A base template for new development repositories. It ships an **agent skill pack** and a
**human-led delivery workflow**, so a new project starts with the process already in place
instead of being invented per-project.

Start a project from this template, then work the flow in
**[workflow.md](workflow.md)**.

## What's in here

| Path | What it is |
|---|---|
| [workflow.md](workflow.md) | The delivery workflow the human Lead Engineer runs, with copy-paste prompts and gates for every phase |
| [AGENTS.md](AGENTS.md) | Rules AI coding agents must follow in this repo |
| [.claude/skills/](.claude/skills/) | The skill pack — one orchestrator + eight specialists |
| [inbox_00/](inbox_00/) | Landing zone for raw client input (gitignored; staged, never committed) |
| [artifacts/](artifacts/) | Everything the workflow produces: intake digests, product docs, design docs, epics |
| [submodules/](submodules/) | Service and sub-repos, integrated as git submodules |

## The coding flow

Work moves one way. Nothing skips a step.

```
inbox_00/            raw client input lands here
    ↓  Phase 0 — intake: inventory, extract, redact, route
artifacts/intake/    redacted digest, fully traceable to source
    ↓  Phase 1 — product & design
artifacts/product/   BRD · PRD · TRD
artifacts/design/    HLD · LLD · openapi.yaml · init.sql · design-spec
    ↓  Phase 2 — decomposition
artifacts/epics/     EPIC-<n>.md · EPIC-<n>-STORY-<m>.md
    ↓  Phase 3 — implementation, one story at a time
code                 in this repo, or in a service under submodules/
    ↓  Phase 4 — epic close-out
```

Each phase has an explicit gate, and the model changes as the work changes — **Opus/Fable for
thinking** (intake, design, decomposition, evaluation, security), **Sonnet for building**. The
phase-by-phase prompts and gates are in [workflow.md](workflow.md).

## The skill pack

Nine skills in [.claude/skills/](.claude/skills/). `coding-agent` is the orchestrator; it invokes
the specialists at the right pipeline stage rather than reinventing their judgment.

| Skill | Owns |
|---|---|
| `coding-agent` | The pipeline: context → plan → execute → evaluate → fill gaps → security → document |
| `context-agent` | The `.context/` linked knowledge graph — the project's long-term memory |
| `system-design-agent` | Architecture decisions: HLD, LLD, contracts, tradeoffs (**what** to build) |
| `design-agent` | UI/UX, brand, motion — the design spec (**how it should look**) |
| `backend-agent` | Services, APIs, data layer, jobs (**how to build the server**) |
| `frontend-agent` | UI implementation, routing, rendering, SEO, performance |
| `qa-agent` | Tests across the pyramid; the ship / don't-ship verdict |
| `security-agent` | Threat modelling and audit; defensive security authority |
| `documentation-agent` | Reference docs (AGENT.md, README, ARCHITECTURE) and dashboards |

Shared conventions live in [.claude/skills/_shared/CONVENTIONS.md](.claude/skills/_shared/CONVENTIONS.md);
the registry is [ROSTER.md](.claude/skills/_shared/ROSTER.md). After adding or removing a skill:

```bash
python .claude/skills/_shared/tools/roster_check.py
```

## Using this template

1. Create your repo from this template, then set the project's own identity in `AGENTS.md` —
   what the project is, its stack, its conventions, its danger zones. **The skills are
   deliberately generic**; they read project specifics from `AGENTS.md` and the context graph at
   runtime, which is what makes them portable.
2. Add your service repos under [submodules/](submodules/).
3. Drop the first client requirement into [inbox_00/](inbox_00/) and start at Phase 0.

## Ground rules

- **No project or client specifics in `.claude/skills/`.** That's what keeps the pack reusable.
  Project facts belong in `AGENTS.md` or `.context/`.
- **Raw client material is never committed.** It stages in `inbox_00/` (gitignored) and only the
  redacted digest ships. Git history cannot be un-published.
- **No secrets, credentials, or `.env` values in git.** See [.gitignore](.gitignore).
- **No agent attribution in commits** — no `Co-Authored-By`, no generated-with trailers. See
  [AGENTS.md](AGENTS.md).

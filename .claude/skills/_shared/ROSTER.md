# _shared/ROSTER.md — the skill-pack registry (single source of truth)

This is the ONE place that lists every skill in the pack and how the orchestrator
(`coding-agent`) reaches it. **Adding or removing a skill = edit THIS table** — and, if the
orchestrator should invoke it, give it a pipeline touchpoint here AND wire that touchpoint into
`coding-agent` (`SKILL.md` + `knowledge/pipeline.md`). Every other doc that needs the roster links
here instead of re-listing it, so the list can't drift out of sync.

Validate after any change:

```
python _shared/tools/roster_check.py
```

It fails loudly if a `skills/<x>/` folder is missing a row, a row points at a missing skill, the
orchestrator stops deferring to this file, or a `specialist` is never wired into `coding-agent`.

## Roster

| Skill | Kind | Role (one line) | Orchestrator touchpoint (`coding-agent` stage · trigger) |
|---|---|---|---|
| `coding-agent` | orchestrator | The conductor: runs the staged pipeline and invokes the specialists | — (this is the pipeline) |
| `context-agent` | specialist | Build/refresh the linked `.context/` knowledge graph | Stage 1 (always) · Stage 7 (update) |
| `system-design-agent` | specialist | Decide architecture — HLD/LLD, contracts, tradeoffs (WHAT to build) | Stage 2 (non-trivial architecture) · mid-build hard calls |
| `security-agent` | specialist | Threat-model + audit; defensive security authority | Stage 2 (pre-code, if sensitive) · Stage 6 (full audit, if prod/public) |
| `design-agent` | specialist | UI/UX + motion design spec (WHAT it looks/feels like) | Stage 2 (if UI) · Stage 5 (FE refine) |
| `backend-agent` | specialist | Build APIs/data/services/jobs (HOW to build the server) | Stage 3/5 (server deliverables) |
| `frontend-agent` | specialist | Build the UI from the design spec (HOW to build the UI) | Stage 3/5 (UI deliverables) |
| `qa-agent` | specialist | Author + run tests across the pyramid; ship/don't-ship verdict | Stage 3 done-gate (tests per phase) · Stage 4 (verdict) |
| `documentation-agent` | specialist | Reference docs (AGENT.md/README/ARCHITECTURE) + dashboards | Stage 7 (document the changes) |

## Rules

- **One source of truth.** Any doc needing the roster links here; none re-lists it. `coding-agent`'s
  INVOCATION MAP defers to this file.
- **Every folder appears here.** A `skills/<x>/` with a `SKILL.md` but no row = drift → validator fails.
- **A specialist needs a live touchpoint.** If the orchestrator should invoke it, name a stage +
  trigger above AND make sure the pipeline actually calls it there (the validator checks the wiring
  exists; only you can confirm the stage is the right one).
- **Kinds:** `orchestrator` (an entry pipeline) · `specialist` (invoked by `coding-agent` at a stage) ·
  `domain` (consulted on demand for expertise) · `standalone` (its own entry pipeline, not conducted
  by `coding-agent`).

## Adding a new skill — the checklist

1. Create `skills/<name>/SKILL.md` with trigger-rich `name` + `description` frontmatter.
2. Add a row here: pick the **kind**, write the one-line role, and (if `specialist`) the stage · trigger.
3. If `specialist`: wire the touchpoint into `coding-agent/SKILL.md` (THE PIPELINE + INVOCATION MAP)
   and `coding-agent/knowledge/pipeline.md` (the owning stage).
4. Run `python _shared/tools/roster_check.py` — green means registered and wired.

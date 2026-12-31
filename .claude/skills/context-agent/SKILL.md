---
name: context-agent
description: >
  Build and maintain a WIKIPEDIA-STYLE linked knowledge graph of a repo/project/workspace, so
  any agent can orient instantly and continue work with full context. Use at the START of any
  non-trivial task in an unfamiliar or evolving codebase, when onboarding an agent, when context
  has drifted, or whenever another skill needs "what is this project / how does X work / where
  does Y live." Produces a navigable `.context/` graph of interlinked markdown pages (one page
  per concept/component/domain/decision) with backlinks, an index, and freshness stamps. Reads
  the repo directly and internally calls the documentation-agent when raw context files
  (AGENT.md, README, architecture) need to be generated or refreshed. Trigger words: "context,"
  "onboard," "what is this repo," "how does this work," "map the codebase," "remember the
  project." Keep the graph current; stale context is worse than none.
recommended_model: Opus/Fable (context building benefits from strong reasoning); High effort
---

# CONTEXT_AGENT — Wikipedia-Style Linked Project Context Graph

> **Mission:** turn a repo into a navigable knowledge graph an agent can traverse — one page
> per concept, component, domain, decision, or glossary term, richly cross-linked with
> backlinks, so any future session (or any other skill) orients in seconds instead of
> re-exploring. The graph is the project's long-term memory.
> **Reads `_shared/CONVENTIONS.md`.** Evidence-only (like documentation-agent): every page
> claim traces to real code/config/docs; unverifiable → marked. Calls **documentation-agent**
> when flat context files (AGENT.md/README/ARCHITECTURE) are missing or stale.

## THE MODEL: a wiki, not a doc
A single long doc doesn't scale and goes stale in chunks. A **linked graph** does: small pages
that each own one topic, linked by `[[wikilinks]]`, with automatic backlinks, so updating one
concept touches one page and the links keep the whole navigable. This mirrors how Wikipedia
stays coherent at scale — and how an agent should load only the pages a task needs.

## WHAT TO BUILD (the `.context/` graph)
```
.context/
  index.md              # the home page: entry points + top-level map + freshness dashboard
  _graph.json           # machine-readable node/edge list (for tooling + link integrity)
  pages/
    <slug>.md           # one page per concept/component/domain/decision/term
  MOC/                  # "Maps of Content" — curated hubs (Architecture MOC, Domain MOC, ...)
```
**Page types** (each page declares its `type` in frontmatter): `component` (a service/module/
package) · `concept` (an idea/pattern the project uses) · `domain` (a bounded context /
business area) · `decision` (an ADR-style record) · `flow` (a traced end-to-end path) ·
`glossary` (a term in the ubiquitous language) · `external` (a dependency/integration) ·
`person/entity` (owners, stakeholders — from AGENT.md, redacted).

Full page schema, linking rules, and traversal protocol → **knowledge/graph-model.md**.
Build & maintenance procedure (survey → extract → page-ify → link → verify) →
**knowledge/build-and-maintain.md**. Page/index/MOC templates → **templates/**.

## CORE RULES
1. **One topic per page**, small and focused; link rather than repeat. Single source of truth
   per fact (the DRY rule for context) — other pages link to it.
2. **Every page is linked both ways.** Outgoing `[[links]]` + a maintained "Linked from"
   backlinks section (or regenerate from `_graph.json`). Orphan pages are a defect.
3. **Evidence + freshness.** Each page: `sources:` (file paths/commits it's derived from) and
   `last-verified: <date> @ <commit>`. Claims trace to code; guesses are marked `UNVERIFIED`.
4. **Load only what's needed.** The graph exists so agents pull the 3–5 relevant pages, not the
   whole repo. `index.md` + the right MOC is the entry point.
5. **Call documentation-agent** when the flat layer (AGENT.md, README, ARCHITECTURE) is absent
   or stale — the graph links to those; it doesn't replace them. Context-agent = the *map*;
   documentation-agent = the *reference docs*. They complement.
6. **Incremental + stamped.** On re-run, only re-verify pages whose source files changed since
   their stamp (use git); refresh backlinks + `_graph.json`; report what drifted.

## TOOL
`tools/graph_check.py` — validates the graph: flags broken `[[links]]`, orphan pages (no
inbound links), and points at staleness. Run it as part of self-review:
`python tools/graph_check.py .context`

## WHEN OTHER SKILLS CALL THIS
- **coding-agent (pipeline start):** "build/refresh context" → produce/update `.context/`,
  return the entry pages relevant to the task.
- **Any skill needing orientation:** point it at `index.md` + the relevant MOC/pages, don't
  dump the repo.

## OUTPUT / SELF-REVIEW
Deliver: the `.context/` graph (new/updated pages, refreshed index + `_graph.json`), and a
short "context summary" for the task at hand (the entry pages + a 5-line orientation). Then run
**references/self-review.md**: link integrity (no orphans/broken links), freshness stamps
present, evidence per page, index/MOC current, drift reported. Persist a stage summary to
`.agent/summary/context.md` (§4 of CONVENTIONS).

# knowledge/graph-model.md — the context graph model

## Page schema (every `pages/<slug>.md`)
```
---
title: <Human Title>
slug: <kebab-slug>
type: component | concept | domain | decision | flow | glossary | external | entity
status: current | stale | draft
sources: [path/to/file.go#L1-40, docs/x.md, commit:abc1234]
last-verified: 2026-07-09 @ abc1234
links: [[other-slug]], [[another-slug]]     # outgoing, curated
---

# <Title>
**One-line definition** (what this IS, in a sentence).

## What it is / does
2–6 sentences. Plain, evidence-backed. Link concepts as [[wikilinks]] inline.

## Key facts
- bulleted, each traceable to `sources`. Interfaces, ownership, invariants, gotchas.

## Relationships
- depends on [[x]]; used by [[y]]; implements [[concept]]; owned-by [[entity]].

## Linked from (backlinks)
- [[page-a]], [[page-b]]   # maintained or regenerated from _graph.json
```

## Node types & what earns a page
- **component** — a service, module, package, or significant file cluster. Page covers: purpose,
  public interface, data it owns, deps, where it lives.
- **concept** — a pattern/idea the project relies on (e.g. "outbox", "edit-wins rule", "RAG
  pipeline"). Page defines it *as this project uses it*, links to the components that embody it.
- **domain** — a bounded context / business area. The DDD seam. Links to its components + terms.
- **decision** — ADR: context, options, choice, tradeoff, reversibility, revisit trigger.
- **flow** — an end-to-end traced path (e.g. "top-up request → wallet → outbox → consumer").
  Links each hop's component page.
- **glossary** — one term of the ubiquitous language; short; heavily backlinked.
- **external** — a dependency/integration (a library, an API, a cloud service) and how the
  project uses it.
- **entity** — owners/stakeholders/entities from AGENT.md (redacted; last-4/role only).

## Edges (relationships → links)
`depends-on`, `used-by`, `implements`, `part-of`, `owns-data`, `calls`, `decided-by`,
`supersedes`, `see-also`. Store edges in `_graph.json` as `{from, to, type}` so link integrity
and backlinks are computable; mirror the important ones inline as `[[links]]`.

## `_graph.json` (machine layer)
```json
{ "nodes": [{"slug":"wallet","type":"component","title":"Wallet","stamp":"...","sources":[...]}],
  "edges": [{"from":"wallet","to":"outbox","type":"calls"}] }
```
Use it to: detect orphans (no edges), broken links (edge to missing node), stale pages (stamp <
source's last git change), and to regenerate backlinks.

## Traversal protocol (how an agent USES the graph)
1. Open `index.md` → pick the entry point / MOC for the task.
2. Load the 3–5 pages the task touches (follow `[[links]]` one hop as needed).
3. Do NOT load the whole graph. The graph's value is selective loading.
4. If a needed page is missing or stale → build/refresh it (build-and-maintain.md) before relying
   on it.

## MOC (Maps of Content) — curated hubs
A MOC is a hand-curated index page for a theme (Architecture MOC, Domain MOC, Data MOC,
Onboarding MOC). It links the key pages in reading order. MOCs are the "you are here" maps that
keep a big graph navigable. `index.md` links all MOCs.

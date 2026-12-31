---
name: context-agent
description: >
  Builds and refreshes .context/, a linked graph of short markdown pages (components, flows,
  domains, decisions, terms) that lets later sessions load only what a task needs. Use when the
  user asks to map, index or remember a codebase, onboard an agent to it, or build, refresh or
  check the context graph; when .context/ exists and work begins on or changes an area it covers;
  or when the coding-agent pipeline reaches its context stage. For a one-off question about how
  code works, just read the code. For README or AGENTS.md, use documentation-agent.
---

# Project context graph

The graph is the project's memory between sessions. It is worth having only if it is true and
small enough to load in part: an agent should answer "how does X work here?" from five pages or
fewer.

## Using an existing graph
Open `.context/index.md`, follow the map for the area, and read the three to five pages the task
touches. Check their stamps against git before relying on them. If a needed page is stale, refresh
it first.

## Structure
```
.context/
  index.md          entry points, links to maps, freshness counts
  _graph.json       nodes and edges
  pages/<slug>.md   one topic each
  MOC/              maps of content: curated reading orders
```
Page types: `component`, `concept`, `domain`, `decision`, `flow`, `glossary`, `external`, `entity`.
Schema, edge types and what earns a page: [knowledge/graph-model.md](knowledge/graph-model.md).
Read it before writing pages. Templates are in `templates/`.

## Building
Procedure: [knowledge/build-and-maintain.md](knowledge/build-and-maintain.md).

- **Page what is hard to see from the code**: why a boundary exists, how a request crosses
  services, what an invariant protects, what a term means here. Skip pages that restate a file.
  A small repo may need fewer than ten.
- **One fact, one page.** Others link to it with `[[slug]]`.
- **Evidence.** Each page lists its `sources` and `last-verified: <date> @ <commit>`. Mark guesses
  `UNVERIFIED`.
- **Links resolve both ways.** Every page is reachable from the index and lists what links to it.
- **Leave out** secrets, personal data and client identifiers.

If the agent file, README or architecture doc is missing or wrong, ask documentation-agent to fix
it, then link to it. The graph connects those docs; it doesn't copy them.

## Refreshing
Diff from the last stamp to HEAD. Recheck only pages whose `sources` changed, add pages for new
components, and mark removed ones `superseded`. Then update backlinks, `_graph.json` and the index
counts. A page you didn't recheck keeps its old stamp.

If the repo has submodules, include the ones in scope and record each one's own commit.

## Check
From the repo root:
```
python .claude/skills/context-agent/tools/graph_check.py .context
```
It fails on `[[links]]` between pages that don't resolve, and lists pages no other page links to.
It doesn't read `index.md`, `MOC/` or stamps, so check those yourself, using `git diff` on each
page's sources for staleness.

## Done
Check [references/self-review.md](references/self-review.md). Report the entry pages for the task,
a five-line orientation (what this is, the area, conventions, danger zones, work in flight), and
what drifted. In a pipeline run, also write `.agent/summary/context.md`.

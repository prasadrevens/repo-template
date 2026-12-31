---
name: context-agent
description: >
  Builds and refreshes the `.context/` knowledge graph: small linked markdown pages, one per
  component, domain, decision or flow, each with sources and a freshness stamp. Use when asked to
  build, refresh or check `.context/`, or to orient in this repo from it.
---

# Context agent

`.context/` holds what the code alone does not show: decisions, domain terms, cross-repo flows and
gotchas. Don't write pages that restate code an agent can read directly.

- `index.md`: entry points and links to the maps in `MOC/`.
- `pages/<slug>.md`: one topic per page, from `templates/page.md`. `type` is component, concept,
  domain, decision, flow, glossary, external or entity.
- `_graph.json`: `{nodes: [{slug, type, title, sources}], edges: [{from, to, type}]}`.

## Rules
1. Every claim traces to `sources`. Mark guesses `UNVERIFIED`.
2. Stamp each page `last-verified: <date> @ <commit>`. A stale page says `status: stale`.
3. A fact lives on one page. Others link to it with `[[slug]]`. No orphan pages.
4. **Refresh incrementally:** `git diff --name-only <last-stamp>..HEAD`, then re-verify only pages
   whose `sources` changed. Mark pages for removed things `superseded`.
5. **To orient,** read `index.md` and the 3 to 5 pages the task touches, never the whole graph.
   Return those pages and a 5-line summary.

Finish with `python ${CLAUDE_SKILL_DIR}/tools/graph_check.py .context`. It reads `pages/` only, so check links in
`index.md` and `MOC/`, and staleness, yourself.

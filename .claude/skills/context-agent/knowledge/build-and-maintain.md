# knowledge/build-and-maintain.md — building & maintaining the graph

## FIRST BUILD (empty or no `.context/`)
1. **Survey** (evidence-gathering, like documentation-agent): read the tree, manifests
   (package.json/go.mod/etc.), entry points, CI, `AGENT.md`/README/docs if present. Run the
   build/test commands to learn ground truth. If the flat layer (AGENT.md/README/ARCHITECTURE)
   is missing or stale → **invoke documentation-agent** to generate it first; the graph links to
   it.
2. **Identify nodes.** From the survey, list the pages worth existing: each significant
   component, the core concepts/patterns, the domains (bounded contexts), the load-bearing
   decisions, the 2–3 critical flows, the glossary terms, the key externals. Right-size — a page
   per meaningful thing, not per file.
3. **Draft pages** (templates/page.md). One topic each; evidence in `sources`; stamp. Define,
   don't pad. Link concepts inline as you write.
4. **Wire edges.** Record relationships in `_graph.json`; add inline `[[links]]`; generate
   backlinks. No orphans — every page reachable from `index.md` via some MOC.
5. **Build MOCs + index.** Curate an Architecture MOC, a Domain MOC, an Onboarding MOC (reading
   order for a new agent), and any others that help. `index.md` = entry points + MOC links +
   freshness dashboard (count of current/stale/draft pages).
6. **Verify** (references/self-review.md) and persist a stage summary.

## INCREMENTAL REFRESH (graph exists)
1. `git diff --name-only <last-stamp>..HEAD` → which source files changed.
2. Mark pages whose `sources` include changed files as `status: stale`; re-verify only those
   (don't re-derive the whole graph).
3. Add pages for genuinely new components/concepts; retire (mark `superseded`, keep as history)
   pages for removed ones.
4. Regenerate backlinks + `_graph.json`; update `index.md` freshness dashboard.
5. Report drift: what changed, what's newly stale/added, what still needs a human/source.

## QUALITY BARS
- **Selective-load test:** could an agent answer "how does X work" by loading ≤5 pages? If not,
  the graph is too coarse or too tangled.
- **Freshness honesty:** a stale page says so; never present stale as current.
- **Evidence:** every non-obvious claim has a source; guesses are `UNVERIFIED`.
- **No duplication:** a fact lives on one page; others link. Duplicated facts drift.

## RELATIONSHIP TO documentation-agent (don't overlap)
- **documentation-agent** = the *reference layer*: AGENT.md, README, ARCHITECTURE.md,
  GAPS_AND_ISSUES — authoritative flat docs, and it can build dashboards.
- **context-agent** = the *map layer*: a linked graph that *indexes and connects* those docs +
  the code into navigable concepts, optimized for selective agent loading.
- The graph links to the docs; the docs don't need the graph. When flat docs are missing,
  context-agent asks documentation-agent to create them, then links them.

# references/self-review.md — context-agent gate (run before "done")

Link integrity: every page reachable from index.md via a MOC? no orphans? no broken [[links]]
(every edge target exists)? backlinks regenerated?
Freshness: every page stamped (last-verified @ commit)? stale pages marked stale, not shown as
current? index freshness dashboard updated?
Evidence: every non-obvious claim traces to `sources`? guesses marked UNVERIFIED? no invented
facts?
Right-size: one topic per page? could an agent answer a typical "how does X work" by loading
≤5 pages? no fact duplicated across pages?
Docs handoff: flat layer (AGENT.md/README/ARCHITECTURE) present & linked; documentation-agent
invoked if it was missing/stale?
Persistence: `.agent/summary/context.md` written; drift reported; `_graph.json` regenerated?
If any = no, fix before reporting done.

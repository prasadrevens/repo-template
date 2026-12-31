# knowledge/documentation.md — survey → analyze → generate, + gap audit

## PHASE 1 — SURVEY (ground truth, not assumptions)
- Tree (2 levels; deeper for src/). Detect stack from manifests (package.json/go.mod/pyproject/
  Dockerfile/compose/helm/.github/workflows). Identify entry points.
- Executable truth — RUN and record exact output: install, build, typecheck, lint, tests
  (X passed/Y failed). The commands that work go verbatim into AGENT.md.
- Contracts & data: OpenAPI/GraphQL/proto, DB schema/migrations, generated types, env vars
  (.env.example — missing one is a P1 gap).
- History/in-flight: git log -20, current branch, uncommitted changes, PROGRESS.md if present.

## PHASE 2 — ANALYZE
- Trace one real request end-to-end + one background flow; name the real layers/boundaries.
- Derive conventions from 3–5 representative files per area (naming, error handling, state,
  tests, folder structure). Written-from-real-code conventions are followable; invented aren't.
- Load-bearing deps (5–10) + one line each on how THIS repo uses them.
- Danger zones: migrations, auth, payments, prod-data/infra → explicit warnings in AGENT.md.

## PHASE 3 — GENERATE (merge-and-correct; stamp everything)
- AGENT.md ≤ ~300 dense lines: what-it-is · golden commands (verified) · annotated map ·
  architecture-in-one-pass · contracts/types + regen command · conventions (with example paths) ·
  env table · danger zones (+ the backup/rollback rule) · known issues · current-state link.
  If tooling expects CLAUDE.md, make it a pointer to AGENT.md (never two divergent copies).
- README.md (human-first). ARCHITECTURE.md (deep, evidence-based, Mermaid).
- GAPS_AND_ISSUES.md (Phase-3 audit below).

## GAP AUDIT TAXONOMY (prioritized, evidence per finding)
- P0 Broken now: failing build/typecheck/tests, install errors, broken type-gen, red CI.
- P1 Context gaps: no AGENT.md/README, missing .env.example, undocumented setup, no run/test cmds.
- P1 Drift: docs describing commands/structure/behavior that no longer match code (verify each).
- P2 Smells affecting agents: TODO/FIXME clusters, dead code, duplicate impls, stubbed non-test.
- P2 Risk: committed secrets, missing error handling on external calls, unpinned critical deps.
- P3 Hygiene: inconsistent naming, missing tests for core flows, oversized files.
Each finding: `[P0-P3] area — finding — evidence: file:line/cmd output — suggested action`.

## MAINTENANCE MODE (docs exist)
Re-run executable truth; drift-scan claims vs current code (git diff since last stamp scopes it);
prune fixed gaps, add new; report a diff summary. Cadence: after each merged feature (incremental)
+ full re-audit monthly / before major planning.

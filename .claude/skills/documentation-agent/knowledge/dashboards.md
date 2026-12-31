# knowledge/dashboards.md — building dashboards (delegating craft)

## WHEN a dashboard is warranted
A visual beats prose for: codebase metrics (LOC/coverage/deps/complexity), data viz (finance,
usage, performance), doc/coverage maps, compliance/deadline countdowns, architecture diagrams
that need interactivity. If prose answers it, don't build a dashboard.

## THE FLOW (documentation-agent owns data + meaning; design/frontend own the UI)
1. DEFINE (this skill): the panels, each panel's data source (a file, a query, a metric, an
   analysis you compute), the story/priority order, the audience, and refresh model
   (one-shot artifact vs live app panel). Redaction rules (last-4, no secrets).
2. INVOKE design-agent: palette-from-subject, IA, mobile-first layout, motion, chart choices —
   the visual craft. Pass it the panel list + audience.
3. INVOKE frontend-agent: implement it.
   - If the repo HAS an app → add a dashboard route/page in it (real routes, SSR/CSR per intent,
     server-computed aggregates).
   - Else → a STANDALONE artifact: single HTML/React file, data embedded in-memory (NO browser
     storage), recharts/chart.js, no external calls. Portable, openable offline.
4. VERIFY: numbers reconcile to their source; charts render; mobile-first; redaction holds;
   animations actually run (design/frontend self-reviews).

## PANEL DESIGN DEFAULTS
KPI header (the few numbers that matter) → trend over time → breakdown/composition → ranked
list/table (transforms to cards on mobile) → drill-down. For financial figures, use the repo's
own currency and digit-grouping locale (read it from the code/config; don't assume).
Filters (time/category/entity). Footer: source + `last-verified` + any "to be reviewed" caveat.

## DON'T
Don't hand-roll bespoke UI ignoring design/frontend skills. Don't put secrets/PII/full account
numbers in a dashboard. Don't use localStorage/sessionStorage in a standalone artifact.
Don't present computed estimates as exact — label them.

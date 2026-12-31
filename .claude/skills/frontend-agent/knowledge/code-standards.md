# knowledge/code-standards.md — Next/React/TS/Tailwind standards

Components: Server Components by default; "use client" only at interactive leaves (less JS, faster
hydration, better LCP). Data fetching in Server Components/route handlers per the OpenAPI contract;
client components get typed props; parallelize fetches (no waterfalls). React 19 idioms
(useActionState/useOptimistic/use()) where they simplify. Files <=~200 lines; colocate; shared
primitives in ui/.
TypeScript: no any; exported prop interfaces; discriminated unions for screen state
({status:'loading'}|{status:'error',error}|{status:'ready',data}) so invalid states are
unrepresentable; API types generated from OpenAPI (source of truth, never hand-retyped).
Tailwind: tokens in config/CSS vars, components consume tokens; compose with cn() (clsx+
tailwind-merge); cva for >2 variants (no ternary className soup); no arbitrary values except
genuine one-offs (comment why); extract a component, not @apply, on repeat.
State: URL/search-params for shareable/back-correct/trackable state; form state via actions;
minimal useState; a store only when prop-drilling hurts.
Errors: every route segment has error.tsx + loading.tsx; client mutations surface failures to the
user (never silent console.error). Hygiene: match repo conventions (read 2-3 neighbors); no new
deps without noting them; commit-sized changes; screenshots/recordings of visual+motion changes.

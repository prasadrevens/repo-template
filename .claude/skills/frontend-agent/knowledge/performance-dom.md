# knowledge/performance-dom.md — fast, few reloads, optimized DOM

Navigation: client-side via <Link>/router (shell persists, prefetch in-viewport); no <a href> for
internal nav (full reload), no window.location for in-app moves, no needless full-tree remounts;
preserve state via layouts + URL state.
Re-renders: colocate state; split context; stable references (useMemo/useCallback WHERE MEASURED,
not reflexively; React.memo for expensive pure subtrees; over-memo is its own cost — profile
first). Keys: stable identity-based, NEVER array index for dynamic/reorderable lists.
Big lists: virtualize beyond ~100 rows. Layout thrash: don't interleave DOM reads/writes in loops;
batch; prefer transform. Hydration: keep client JS small; no Date.now()/random/browser-only in
server-rendered markup; stream. Mutations REVALIDATE in place (revalidatePath/Tag or client cache
invalidation) — never a full reload to refresh. Assets: next/image (sizes, priority on LCP),
next/font (no CDN link, no CLS), dynamic-import heavy client components.
Core Web Vitals: LCP<2.5s (SSR above-fold, priority hero, preconnect); INP<200ms (free main
thread, debounce, break long tasks); CLS<0.1 (reserve media space, next/font, animate
transform/opacity only). Measure real vitals; a regression is a bug.

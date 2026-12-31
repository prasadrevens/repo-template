# knowledge/architecture.md — frontend architecture (intent → routing/rendering/SEO/analytics)

## INTENT INFERENCE (the highest-leverage habit)
Per feature, infer purpose and let it pick the architecture:
- Should Google find/rank it? → own indexable URL + server-rendered (SSG/ISR/SSR, never
  client-only) + sitemap entry + metadata/OG + JSON-LD + semantic headings.
- Shareable/bookmarkable/deep-linkable? → real canonical URL rendering that state on cold load.
- Must measure usage? → a route change (URL change) fires a pageview; or explicit virtual pageview.
- Author-driven/growing (blog/listings/docs)? → data/CMS/file-driven dynamic routes
  (/blog/[slug]) auto-added to sitemap; never hand-added pages or in-memory tabs.
- Private/highly interactive/not for search? → client rendering fine.
The blog bug: content for discovery MUST be statically-generated dynamic routes with per-post
metadata + JSON-LD + auto-sitemap — a client tab/modal is the wrong implementation regardless of
phrasing. The trackability bug: several "pages" on one master URL = one pageview = blind; give
each a real route, or fire explicit virtual pageviews.

## URL & ROUTING
One destination = one canonical URL (renders on cold load, back/forward correct, linkable).
Client-side nav via <Link>/router (shell persists, no full reload) that STILL changes the URL.
Route structure mirrors the domain; URLs are a contract (add redirects, don't break). Layouts for
shared shell; route groups to organize; parallel/intercepting routes for modal-with-URL.

## RENDERING STRATEGY (per route, by intent)
SSG (same for everyone + SEO/speed: marketing/blog/docs/pricing) · ISR (changes but not
per-request; SEO+freshness) · SSR (personalized + needs SEO/first-paint or always-fresh) · CSR
("use client" islands: interactive/private/not-for-search) · Streaming+Suspense (fast shell, slow
data). Default: server-render public/SEO/first-paint; client-render interactive private parts;
push "use client" to leaves.

## SEO FLOOR (public routes)
generateMetadata per route (title/desc/canonical/OG); app/sitemap.ts GENERATED FROM THE CONTENT
SOURCE + robots.ts; JSON-LD (Article/Product/BreadcrumbList/Organization) in SSR HTML; semantic
HTML (one h1, real <a> links, alt text); CWV as an SEO input (LCP<2.5s/INP<200ms/CLS<0.1);
canonical + duplicate control.

## ANALYTICS / TRACKABILITY FLOOR
App Router does NOT auto-fire SPA pageviews — wire a client tracker on usePathname()+
useSearchParams() in the root layout. Real routes then track for free. Intentional same-URL views
fire explicit virtual pageviews. Named events from the user's action; gate on consent; no PII in
payloads; report client errors + Web Vitals.

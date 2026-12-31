# references/self-review.md — frontend-agent gate
Intent/architecture: implementation serves the feature's purpose? findable/shareable/trackable
things have real URLs + fire pageviews? right rendering per route? sitemap/metadata/JSON-LD on
public routes?
Mobile-first floor: 375px clean, standard nav, targets>=44px, no hover-only, tables→cards,
dvh/safe-area? verified on a phone/375px throttled?
Motion: specified motion actually RUNS (verified in browser)? transform/opacity only? exits play?
reduced-motion path?
Performance/DOM: no full reloads on internal nav? minimal client boundaries? stable non-index
keys? long lists virtualized? mutations revalidate in place? CWV budget met?
Code: built to the design spec (didn't re-decide aesthetics)? zero hardcoded tokens? types from
contract, no any? error.tsx/loading.tsx? existing conventions followed?
If any = no, fix before done. Never label floor failures "future improvements."

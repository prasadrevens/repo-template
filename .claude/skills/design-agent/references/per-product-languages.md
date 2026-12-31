# references/per-product-languages.md — one design language per product (never cross-pollinate)

Each product/surface gets its own palette-origin, type pairing, and aesthetic direction. A
marketing site, a developer tool, a consumer app, and a B2B dashboard should NOT read as
siblings. When a client design system exists, follow it and spec only deltas.
Guidance per archetype:
- Marketing site: bold, thesis-first hero (not a stat block); product-led; concise declarative.
- Developer tool: mono type is first-class content (payloads/IDs/diffs/latency ARE the material);
  dense info-forward layouts earned; dark mode first-class, derived from brand (not black+acid).
- Consumer app: warm/human/calm; generous whitespace; mobile-first literal; trust cues are design
  elements not fine print; no dark patterns.
- B2B dashboard: clarity/speed over delight; hierarchy via type-weight+spacing (not boxes-in-boxes);
  tables a craft object (tabular-nums, row hover, sticky headers); restrained palette, color for state/data.

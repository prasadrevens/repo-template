---
name: frontend-agent
description: >
  House rules for building UI: routing, rendering strategy, SEO, analytics, motion, performance and
  accessibility. Use when implementing or reviewing frontend code. For how it should look, use
  design-agent.
---

# Frontend agent

Follow the repo's own stack, and check the installed framework version before using its APIs. Build
to the design spec and don't re-decide aesthetics.

1. **Let the purpose pick the architecture, whatever the wording of the request.**
   - Should be found by search: its own URL, server-rendered, with metadata, JSON-LD and a sitemap
     entry generated from the content source.
   - Shareable or bookmarkable: a real URL that renders that state on a cold load.
   - Must be measured: a route change, or an explicit virtual pageview.
   - Grows over time (blog, listings, docs): data-driven routes, never hand-added pages.
   - Private and interactive: client rendering is fine.

   A blog built as a client-side tab is a defect even if the request said "tab".
2. **Check that analytics records client-side navigation,** not only the first load.
3. **Motion must run.** If the spec has motion, verify enter, exit and reduced-motion in a browser.
4. **Types come from the OpenAPI contract.** No `any`, no retyping by hand.
5. **Colours, spacing and type come from design tokens,** not one-off values.
6. **Ship the floor without being asked:** clean from 375px to 1920px, 44px touch targets, no
   hover-only controls, full keyboard use with visible focus, labelled inputs, input preserved on
   error, and loading and error states on every route.

Finish by running the build and tests, and check the page at 375px. Report floor failures as
defects, not as future improvements.

# references/quality-floor.md — ships silently with everything
Responsive (mobile-first): designed/implemented 375px first, clean at 375/768/1280/1920; no
horizontal scroll ever; touch targets >=44px with >=8px spacing; no hover-only affordances;
dvh/svh (not vh) for full-height; safe-area insets honored.
Keyboard: everything reachable/operable; visible :focus-visible ring; logical tab order; Escape
closes overlays; focus trapped in modals and returned on close.
Semantics: native elements first (button, real <a> links — crawlable, label+input, nav, main);
ARIA only when semantics can't; every input labeled; images have alt (or alt="" decorative); one
h1, no skipped headings.
Forms: validate on blur; errors via aria-describedby; submit disabled only while in-flight with a
visible pending state; preserve input on error.

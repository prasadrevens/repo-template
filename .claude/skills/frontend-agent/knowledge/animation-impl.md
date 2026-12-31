# knowledge/animation-impl.md — make motion actually run (implementing the design spec's motion)

Why animations fail + the fix:
- Animating layout props (width/height/top/left/margin) → jank. Fix: animate transform + opacity
  only; FLIP/layout for size/position.
- Exit animations don't play (React unmounts immediately). Fix: exit-aware wrapper (AnimatePresence).
- Enter transition doesn't fire (mounts in final state). Fix: animate from an initial state
  (library initial/animate or mount-triggered class), not a CSS transition on a static element.
- SSR/hydration flash. Fix: set initial visual state so first paint matches animation start; avoid
  layout-shifting entrances.
- Reduced motion ignored. Fix: every animation has a prefers-reduced-motion: reduce path (fade/none).
Tool choice: CSS transitions/keyframes for micro-interactions; Motion (Framer Motion) for
orchestration/enter-exit/scroll-reveal(whileInView)/shared-layout; View Transitions API for route
transitions (fallback); IntersectionObserver for scroll triggers without a library.
Use the design spec's motion tokens (durations/easings). Deliver working motion and VERIFY in the
browser (reduced-motion off, correct property, mount timing, 60fps). Static UI after motion was
specified = defect.

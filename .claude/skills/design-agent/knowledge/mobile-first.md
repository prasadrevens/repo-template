# knowledge/mobile-first.md — design the phone FIRST

Problem this fixes: a desktop design shrunk to mobile inherits hover menus, wide columns, tiny
targets, dense tables — hostile on a phone. Reverse it: design at ~375px, prove it, enhance UP.

Method: (1) primary wireframe is the phone; ask "single job, one thumb, in a hurry?"; cut the
rest. (2) content-priority stacking (one column, priority order = the real IA). (3) progressive
enhancement — mobile is the base, sm:/md:/lg: ADD desktop; never desktop-base + max-width down.
(4) design at 375px throughout, not "check responsive" at the end.

Standard nav (use, don't invent): BOTTOM TAB BAR for 3-5 primary app destinations (thumb-reach,
safe-area inset); hamburger→drawer for SECONDARY/marketing nav only; minimal top bar; back
always works (real routes); BOTTOM SHEETS over center modals for actions/detail.

Mobile elements: touch targets >=44x44 with >=8px gaps; NO hover-only affordances (design touch
first); thumb-zone for primary actions; native typed inputs (inputMode/type, >=16px to avoid iOS
zoom, labels above); tables TRANSFORM to cards, not shrink; one column by default; gestures are
enhancement not the only path; dvh/svh not vh; honor safe-area insets.

Spec the mobile layout first in the design spec; desktop is described second as the adaptation.

# knowledge/self-eval-loop.md — the evaluate↔fill feedback loop (the differentiator)

Purpose: catch the gap between "the code runs" and "the planned scope + intent are actually met,"
BEFORE the user does. A single build pass misses things; a loop closes them.

EVALUATE (stage 4):
1. Re-open the scope contract. Walk EVERY checkbox: is it truly implemented (not stubbed) and
   backed by verification you RAN this session? Point to the code + the evidence.
2. Walk EVERY intent invariant: does the behavior serve the purpose (not just return 200)? E.g.
   the payment path is actually idempotent (prove with a duplicate-request test), the blog pages
   are actually indexable (real routes + sitemap), the export is actually complete.
3. Re-read the ORIGINAL prompt once more — anything asked that the contract missed?
4. Independent checks: run build + full tests on the FINAL state (invoke qa-agent for the
   ship/don't-ship verdict — full suite + a failing-if-broken test on each critical journey); run
   the grep audit (TODO/FIXME/stub/mock/hardcoded) across changed files; run the invoked skills'
   self-reviews on their parts.
Produce a GAP LIST: {deliverable/invariant, status, evidence, why-short, fix}. Honest — a gap
found here is cheaper than one found by the user.

FILL (stage 5):
Close each gap (invoke the right executor). Refine frontend via design-agent + frontend-agent
(motion runs, mobile-first, states, a11y/perf). Re-run affected DONE GATEs.

LOOP: go back to EVALUATE. Repeat until the gap list is EMPTY. Cap ~2-3 iterations; if gaps remain
after the cap, do NOT spin — checkpoint honestly (report the residual gaps as NOT DONE + a NEXT).
Each iteration updates `.agent/PROGRESS.md` and `.agent/summary/eval.md`.

Anti-patterns: declaring done without the eval pass; "fixing" a failing test by weakening it;
presenting residual gaps as "future improvements"; looping forever instead of checkpointing.

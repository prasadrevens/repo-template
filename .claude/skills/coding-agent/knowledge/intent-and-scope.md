# knowledge/intent-and-scope.md — capture WHY, then enumerate WHAT

INTENT (before the contract): answer (infer from context; ask only if it changes architecture)
- What problem does this solve for the user/business?
- What does "correct" mean beyond "it runs" (the invariants/edge cases the intent implies)?
- What would make it FAIL its purpose even if it passes the literal spec?
Backend examples: "retry the payment call" ⇒ intent is never-double-charge ⇒ IDEMPOTENCY, not a
loop. "Export user data" ⇒ GDPR portability ⇒ complete data + async job + authz + audit. "Make
import faster" ⇒ handle real volume ⇒ batching/streaming/backpressure/resumable. Frontend intent
(discoverable/shareable/trackable) is owned by frontend-agent — invoke it, don't duplicate.
Rule: if the implementation satisfies the words but not the purpose, implement for the purpose and
record it. Intent-bearing requirements become checkboxes too.

SCOPE CONTRACT (enumerate everything; templates/scope-contract.md):
Read the ENTIRE prompt/handover (requirements hide mid-doc). List:
- Objective (one line); Intent + invariants.
- Phases, each with per-DELIVERABLE checkboxes (unit = smallest independently verifiable behavior;
  "auth = signup/login/reset/refresh" = 4 boxes). Under-itemizing = silent scope loss.
- Skills to invoke per stage (design/security/system-design/docs) + at which stage.
- Out of scope (explicit). Verification per phase (tests/curl/criteria; define if absent).
- Ambiguities, each with the assumption you'll proceed on. Estimated risk (which phase blows up).
RECONCILE: count requirement-bearing statements (must/should/add/ensure/bullets/steps) vs
checkboxes; more requirements than boxes ⇒ you missed some; fix first.
Gate on ambiguity not ceremony: minor → state assumption + proceed; architecture/data-shape
changing → STOP and ask (or consult system-design-agent) before code.
Mirror into the todo tool: one item per deliverable + one per DONE GATE.

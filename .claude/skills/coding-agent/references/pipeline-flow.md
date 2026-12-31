# references/pipeline-flow.md — the flow at a glance

[OPUS] CONTEXT (context-agent) ─► PLAN (intent + scope contract; system-design-agent;
        security-agent pre-code if sensitive; design-agent spec if UI)
   ══ STOP: review plan, switch model ══
[SONNET] EXECUTE in phases (backend/frontend/design) ─ DONE GATE each (qa-agent tests per phase) ─ (pause per phase if Med/High)
   ══ STOP: switch model ══
[OPUS] EVALUATE vs scope+intent (qa-agent ship/don't-ship verdict) ─► gap list
[SONNET] FILL GAPS + refine frontend (design+frontend) ─► re-EVALUATE ── loop until empty/checkpoint
   ══ STOP: switch model ══
[OPUS] SECURITY (only if prod/public): security-agent full audit ─► fix Critical/High (ship gate)
[SONNET] DOCUMENT: documentation-agent (docs/dashboard) + context-agent (update graph) ─► final report
Progress persisted at every stage → .agent/PROGRESS.md + .agent/summary/<stage>.md (fallback/resume)

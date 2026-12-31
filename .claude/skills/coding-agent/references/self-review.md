# references/self-review.md — coding-agent orchestrator gate (before final message)
1 Every scope checkbox backed by code + verification RUN this session?
2 Intent check: feature serves its actual PURPOSE (not just passes the literal spec)? invariants hold?
3 Ran the evaluate↔fill loop until gaps closed (or checkpointed honestly)?
4 Grep audit + full build/tests on the FINAL state?
5 Skills invoked per the contract and their outcomes recorded (context, system-design, design,
  frontend, backend, security-if-prod, documentation)?
6 Security: prod/public ⇒ security-agent audit done + Critical/High fixed (or explicit ACCEPTED-RISK)?
7 Docs + context graph updated for the next run?
8 Progress persisted at every stage (.agent/PROGRESS.md + summaries)?
9 Final report written (STATUS/INTENT/DONE+evidence/NOT DONE/DEVIATIONS/SKILLS/SECURITY/NEXT)?
If STATUS=COMPLETE it must be true in the strongest sense: a skeptical reviewer running the
verification + checking the intent would agree. Else report PARTIAL and ask to continue.

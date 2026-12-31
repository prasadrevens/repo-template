# references/self-review.md — documentation-agent gate

Evidence: every claim traces to a file read or command run THIS session? unverifiable marked?
no invented attributions/CVEs/versions? tools/commands actually run and output recorded?
Docs: AGENT.md dense & ≤~300 lines, golden commands verified, danger zones + backup/rollback
rule present? merged-and-corrected human content (not clobbered)? stamped last-verified@commit?
Single-source-of-truth per fact (no cross-file duplication/drift)?
Gaps: GAPS_AND_ISSUES prioritized P0-P3 with file:line evidence + action?
Dashboards (if built): data reconciles to source? design-agent + frontend-agent invoked (not
hand-rolled)? redacted? renders + mobile-first + animations run? no browser storage in artifact?
Honesty: coverage gaps stated, not implied-complete? `.agent/summary/docs.md` written?
If any = no, fix before done.

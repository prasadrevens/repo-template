# references/severity-and-report.md — severity model + findings report

SEVERITY (exploitability × impact; state assumptions): Critical = trivially exploitable + severe
(unauth RCE, auth bypass, secret→prod, IDOR exposing all users, SSRF→metadata creds) · High =
modest effort/high impact behind one condition (stored XSS, SQLi behind auth, broken authz on
sensitive action, unencrypted PII, weak password hashing) · Medium = specific conditions/moderate ·
Low = hard/low impact · Info = hardening. A chain of Lows composing into a real path is rated by the
chain's outcome.
FINDINGS (SECURITY_FINDINGS.md), per finding: [SEV] title · category · location(file:line/resource) ·
evidence(SAFE minimal reproducing indicator) · impact · exploitability · root cause · remediation
(specific, for coding/DevOps to apply) · systemic note (other places same pattern) · status(OPEN/
FIXED/ACCEPTED-RISK+owner).
HEADER: target@sha · stage(pre-code/post-code/infra/ci-cd/continuous) · scanned(tools+manual areas) ·
summary(Critical/High/Med/Low/Info counts) · MUST-FIX-BEFORE-SHIP(the ship gate) · verification(cmds
run + results) · COVERAGE GAPS(what was NOT reviewed + why). Never imply coverage not achieved.

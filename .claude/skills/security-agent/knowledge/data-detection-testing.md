# knowledge/data-detection-testing.md — privacy, detection/response, testing

DATA PROTECTION & PRIVACY (GDPR / India DPDP): classify PII/sensitive per store (drives controls);
minimize + purpose-limit; encrypt in transit + at rest (envelope for most sensitive; keys in Key
Vault); PII access authz-scoped + audit-logged, no cross-user leakage in queries/exports/RAG; consent
+ lawful basis (gate analytics/marketing, record + honor withdrawal); data-subject rights — access/
portability (complete export) + erasure (real delete across stores + backup policy); residency +
cross-border transfer control + vet processors (LLM/analytics providers); breach readiness depends on
detection logging.
DETECTION & INCIDENT RESPONSE (assume breach): log security events for forensics (correlation IDs,
immutable where it matters, redacted); alert on the meaningful (authz-denial spikes, mass data access,
new admin grant, stuffing, unexpected egress); blast-radius containment (least privilege, segmentation,
short-lived creds, tenant isolation); response runbook for a lean team (revoke a leaked cred, rotate
keys, disable an account, take a service offline, preserve evidence, who decides); kill-switches
(feature flags) + fast rotation built BEFORE needed; tested backups + restore (RTO/RPO for crown-jewel
data).
SECURITY TESTING METHODOLOGY (which tool finds which class): SAST (semgrep/gosec/bandit — injection/
unsafe APIs/hardcoded secrets; blind to logic/authz) · SCA (pnpm audit/govulncheck/pip-audit/grype —
known-CVE deps, prioritize by reachability) · secret scan (gitleaks/trufflehog across history) · IaC
(tfsec/checkov/kubescape/kube-bench) · DAST (ZAP on authorized staging) · fuzzing (parsers/boundaries) ·
MANUAL review + threat modeling (the scanner-blind, highest-value bugs: authz/IDOR, business logic,
LLM, crypto/attestation) · pentest/red-team (periodic, crown jewels, before launches). Tools find
known-knowns; the manual audit finds what causes breaches — DO BOTH.

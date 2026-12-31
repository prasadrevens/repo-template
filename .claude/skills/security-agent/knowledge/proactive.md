# knowledge/proactive.md — secure design + threat modeling (before code)

SECURE DESIGN PRINCIPLES (review any plan against these first): fail secure/closed; COMPLETE
MEDIATION (authorize every access to every object every time — the IDOR antidote); least privilege
+ separation of duties; economy of mechanism (simple > clever); defense in depth; secure defaults;
never trust the client; minimize attack surface; least common mechanism + psychological
acceptability (make the secure path the easy path).

THREAT MODELING (STRIDE per component + data flow):
Spoofing→strong authN/mTLS/signed tokens · Tampering→TLS/integrity/DB constraints/signed artifacts ·
Repudiation→audit logs on sensitive ops · Info disclosure→encryption/authz/minimal errors/no secrets
in logs · DoS→rate limits/quotas/timeouts/caps/pagination · Elevation→server-side authz everywhere/
least privilege/no client-trusted roles.
Process: (1) draw the data flow + every trust boundary (client↔API, API↔DB, service↔service, app↔LLM,
app↔metadata). (2) enumerate crown-jewel assets. (3) STRIDE each boundary (likelihood/impact/control/
gap). (4) ATTACK TREES for crown jewels (root=attacker goal, branches=paths; each path needs a
defense). (5) prioritize (risk-based) → security requirements. (6) 3-5 abuse cases per feature, each
with a defense. Keep the model living.

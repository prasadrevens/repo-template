# knowledge/code-audit.md — code audit (OWASP + API Top 10 + LLM Top 10)

Injection: no string-concat queries/commands; parameterized/prepared only; ORM bound params;
allowlist+coerce Mongo filters (reject raw $ operators); never user input to a shell; escape templates.
Authentication: verify JWT signature+alg+exp/aud/iss server-side; CSPRNG single-use short-lived reset
tokens; rate-limit+lockout on login; PKCE+state on OAuth; MFA for sensitive; never trust client claims.
AUTHORIZATION — #1 breach source (IDOR/BOLA/BFLA): every data access filtered by the authenticated
principal (WHERE user_id=$current); function-level access enforced server-side; deny by default;
tenant scoping at the query layer; TEST with a second user's token. Audit HARDEST — scanner-blind.
Input/output: XSS (keep React escaping, DOMPurify for raw HTML, strict CSP); path traversal (confine
to base dir); XXE (disable entities); SSRF (allowlist, block private/link-local incl 169.254.169.254
metadata, no internal redirects); deserialization (schema-validated JSON, no pickle on untrusted);
mass assignment (bind allowlisted fields).
API (Top 10): validate every request vs OpenAPI at runtime; per-route rate limits; strict CORS; cap
page size + query depth; generic errors; no shadow endpoints.
Crypto & TEE: no home-rolled crypto; AES-GCM w/ unique nonces; Argon2id for passwords; CSPRNG tokens;
keys in a manager not source; TLS 1.2+; crypto agility + PQC-vs-QKD awareness. Confidential computing:
attestation gates key release (MAA verified BEFORE AKV SKR); policy pins the enclave measurement (not
allow-all); decrypt inside TEE; validate ECALL/OCALL inputs.
Sessions/CSRF: HttpOnly+Secure+SameSite cookies; short revocable sessions; CSRF tokens/SameSite;
security headers (HSTS/CSP/frame-ancestors/X-Content-Type-Options).
Secrets: scan history; anything in a client bundle/NEXT_PUBLIC_ is public; rotate leaks (MUST-ROTATE).
Supply chain: run pnpm audit/govulncheck/pip-audit vs actual versions; pin+lockfiles; patch by
reachability; SBOM.
Business logic & races (SCANNER-BLIND, audit by hand): TOCTOU on balances/quotas; idempotency on
payment/top-up; negative/overflow amounts; step-skipping; price tampering; concurrent check-then-act →
atomic ops/row locks/idempotency keys/server-side revalidation/state machines.
Logging: no secrets/PII; no stack traces to clients; log security events (auth/authz/admin) + alert.
LLM (Top 10): treat all LLM inputs (user/RAG/tool/web) as untrusted (prompt injection); never eval/
render/execute LLM output unsanitized; least-privilege tools + human-in-loop for destructive/paid;
scope RAG to requester authz; token caps; validate fine-tune data provenance.

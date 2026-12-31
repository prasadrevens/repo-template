# Security Testing — verifying that vulnerabilities are *absent*

Security testing here means **defensive verification**: automated checks and regression tests that
prove security controls are present and that known vulnerability classes are handled safely. The
QA agent builds the test harness, wires the scanners into CI, and writes the assertions. The
**security agent owns the threat model and any specific attack-vector work**; QA turns its findings
into permanent, automated tests.

## Scope line (important)

- **In scope for QA:** running standard security scanners (SAST/DAST/dependency/secret), writing
  regression tests that assert an app **safely handles** malformed/hostile input (rejects it,
  doesn't leak, doesn't execute it), verifying authentication and authorization are enforced,
  fuzzing endpoints to find crashes, and gating CI on all of it. This is the same defensive
  verification every serious engineering org runs.
- **Out of scope for this skill:** developing working exploits, offensive tooling, or attack
  payloads intended to actually compromise a system. Probe inputs in security *tests* are the
  canonical benign strings used to **confirm a control works** (e.g. verifying a query is
  parameterized by checking a classic injection string is treated as a literal), not a toolkit for
  breaking in. Anything requiring real attack development belongs to a sanctioned security process
  and the security agent, not here.

The mindset that makes this valuable: assume input is hostile and assert the system defends
itself. A security regression test is "given this nasty input, the system responds *correctly and
safely*" — kept forever so the vulnerability can never return.

## The scanning layers (automate all of these in CI)

The highest-leverage security testing is automated scanning wired into the pipeline — it runs on
every change with no human effort:

1. **SCA — dependency scanning.** Most real-world vulnerabilities come in through dependencies.
   Scan the lockfile against known-CVE databases on every build and fail on high-severity issues.
   Tools: `npm audit` / `pip-audit` / `govulncheck` / OWASP Dependency-Check, or Snyk/Dependabot/
   Trivy. **This is the single best ROI security control** — wire it first.
2. **Secret scanning.** Catch committed credentials (API keys, tokens, private keys, connection
   strings) before they reach history. Tools: `gitleaks`, `trufflehog`, or platform secret
   scanning. Run as a pre-commit hook *and* in CI. A leaked key in git history is a breach.
3. **SAST — static analysis.** Scan source for insecure patterns (injection sinks, unsafe
   deserialization, weak crypto, path traversal). Tools: Semgrep (fast, great rulesets),
   CodeQL, Bandit (Python), gosec (Go), ESLint security plugins (JS/TS). Tune out false positives
   so the signal stays trusted.
4. **DAST — dynamic scanning.** Scan the *running* app for issues static analysis can't see
   (misconfig, exposed endpoints, missing security headers). OWASP ZAP (baseline scan is CI-
   friendly) against a staging instance. Point it at test/staging, never prod.
5. **Container / IaC scanning.** If the repo ships containers or Terraform: Trivy/
   Grype for image CVEs, `tfsec`/`checkov` for infra misconfig (public buckets, open security
   groups, unencrypted volumes). Confidential-computing/attestation configs get extra scrutiny.

## Authorization & authentication tests (write these as regular tests — highest ROI)

Broken access control is consistently the #1 real-world vulnerability class, and it's exactly what
automated tests catch well. These are ordinary API/E2E tests with a security lens:

- **AuthN is enforced:** every protected endpoint returns 401 without a valid token; an expired/
  malformed/tampered token is rejected. Keep one test per protected route (or a parametrized sweep
  over the route table).
- **AuthZ is enforced (the big one):** a user with role X **cannot** perform role-Y actions (403,
  not 200). Test the *negative*: low-privilege user hitting an admin endpoint gets denied.
- **Object-level authorization (IDOR/BOLA):** user A **cannot** read or modify user B's resource by
  changing an ID in the URL/body. This is the most common and most damaging access-control bug —
  write an explicit test: authenticate as A, request B's object, assert 403/404, **not** B's data.
- **Auth flows:** password reset can't be replayed or used cross-account; session invalidates on
  logout; rate limiting on login (assert lockout/throttle after N failures).

These belong in the normal suite and run at pre-merge — they're fast and catch the vulnerabilities
that actually get exploited.

## Safe-input-handling regression tests

For each injection/handling class, the test asserts the app **handles hostile input safely** — it
does not prove you can break in, it proves you can't:

- **SQL/NoSQL injection:** send the canonical probe (`' OR '1'='1`, `"; DROP ...`, `{$gt:""}`) to
  inputs that reach a query; assert the input is treated as a literal value — the query returns the
  correct (empty/normal) result, no error, no extra rows, no DB error leaked. (This *verifies*
  parameterization; the fix is always parameterized queries, which the coding agent owns.)
- **XSS:** submit `<script>`-style payloads to fields that render into HTML; assert the output is
  escaped/encoded (the payload appears as inert text, not executed). Test both stored and reflected
  paths.
- **Command/path injection:** send shell metacharacters / `../` traversal to inputs that touch the
  OS/filesystem; assert rejection or safe handling (no traversal outside the allowed root, no shell
  execution).
- **SSRF:** for features that fetch a user-supplied URL, assert internal/metadata addresses are
  blocked.
- **Deserialization / mass assignment:** assert unexpected fields in a payload can't set protected
  attributes (e.g. a user can't send `"role":"admin"` and get promoted).
- **Security headers & config:** assert the app sets the expected headers (CSP, HSTS,
  X-Content-Type-Options, etc.), doesn't leak stack traces in 500s, and doesn't expose debug/
  actuator/admin endpoints in prod config.

## Fuzzing (find the crash you didn't imagine)

Throw large volumes of malformed/random/boundary input at parsers and endpoints and assert the app
doesn't crash, hang, corrupt state, or leak — it should reject cleanly. Approaches:

- **Property-based testing** (Hypothesis for Python, `testing/quick`/`go-fuzz`/native Go fuzzing,
  fast-check for JS): generate inputs satisfying a property and assert an invariant holds for all of
  them. Excellent for parsers, validators, serializers.
- **API fuzzing from the spec:** `schemathesis` generates requests from an OpenAPI spec and flags
  responses that violate the schema or 500 — a defensive way to find unhandled inputs across the
  whole API with little effort (also noted in the API-testing reference).

## Coordinating with the security agent (the protocol)

- **The security agent provides:** the threat model (what an attacker would target and why), the
  specific vulnerability classes that matter for *this* app and domain, prioritized findings from
  scans/reviews, and guidance on which attack surfaces need the most testing.
- **QA provides back:** a permanent regression test for **every** finding (so a fixed vuln can't
  return), the scanners wired into CI with sane severity gates, the authz/authn test coverage over
  the route table, and a report of which surfaces lack security tests.
- **The coding agent implements the fixes** (parameterized queries, output encoding, access-control
  checks, dependency bumps); QA writes the failing-then-passing test that guards each fix.

If no security agent is present, run the scanner layers and the authz/authn + safe-handling tests
above as the baseline, and flag in the run report that a dedicated security agent (and, for
anything beyond automated scanning, a professional security review / pentest) would strengthen
coverage. Be honest about the limit: automated defensive testing catches known classes and
regressions; it does not replace a human security assessment for high-risk systems.

## Pipeline placement

- **Pre-commit:** secret scanning.
- **Pre-merge:** SCA (dependencies) + SAST + authz/authn + safe-handling tests. Fail on high-
  severity.
- **Pre-deploy:** DAST + container/IaC scan against the release candidate on staging.
- **Continuous:** re-run SCA on a schedule (new CVEs land against unchanged code) and on
  dependency updates.

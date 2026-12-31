# references/self-review.md — backend-agent gate
Contracts: implemented to the OpenAPI/proto; types generated not hand-typed; request validation at
the boundary; consistent error envelope + documented codes?
Data integrity: parameterized queries only; txn scoped to one aggregate; row lock/optimistic
concurrency on contended & money paths; DB constraints present; N+1 avoided?
Correct under retries: idempotency on money/non-idempotent endpoints; consumers dedupe; outbox for
dual-write?
Authz: every data access filtered by principal + tenant, deny by default; security-agent invoked
for sensitive surfaces?
Reliability: timeouts on all remote calls/queries; bounded retries w/ backoff+jitter; failures
handled per convention, not swallowed; graceful degradation where it matters?
Migrations: additive + reversible; rollback exists; destructive DDL gated on data?/backup?/
rollback?
Observability: structured logs (no secrets/PII, correlation IDs); key metrics; traces?
Evidence: build + tests RUN this session and pass (paste result)? no stub presented as done?
If any = no, fix before done.

# knowledge/services-and-structure.md — hexagonal structure, jobs, observability

Hexagonal (ports & adapters): domain core = pure business logic, zero framework/IO deps, defines
ports (interfaces). Adapters (HTTP handler, DB repo, queue, cache, LLM client) plug in at the
edges and depend inward. Handlers are thin (parse → call domain → serialize); repos implement
persistence ports; the core is unit-testable without a DB.
Package layout by DOMAIN (billing/wallet/evals), not by framework layer (controllers/models).
Config: from env/secret manager (never source); validate at startup; fail closed on missing
required config.
Background jobs/queues: slow/retryable/decoupled work off the request path; idempotent workers;
dead-letter queue for poison messages; visibility timeouts. Prefer a queue (incl. Postgres SKIP
LOCKED) before a streaming platform — streaming only for replay/ordering/high-throughput needs.
Observability: structured logs with correlation/trace IDs, PII/secret-redacted; RED metrics (rate/
errors/duration) per endpoint + USE for resources; distributed tracing across hops; alert on SLO
burn. Health/readiness endpoints.
Testing: fast unit tests on the pure core (hexagonal makes this trivial); integration tests on
adapters against a real DB/queue; contract tests against the OpenAPI/proto; property tests for
invariants (balance never negative, idempotent handler safe to re-run).

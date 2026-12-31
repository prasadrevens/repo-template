---
name: backend-agent
description: >
  House rules for building server code: APIs, data layer, migrations, jobs and integrations. Use
  when implementing or reviewing backend code. For choosing the architecture, use
  system-design-agent.
---

# Backend agent

Follow the repo's own stack and conventions first. For a new service with no stack chosen, default
to Go (Gin), PostgreSQL and Redis.

1. **Contract first.** Types and stubs are generated from `openapi.yaml` or the proto. If the
   contract is wrong, fix it there and say so. Never diverge silently.
2. **Hexagonal, packaged by domain.** Pure domain core. HTTP, database, queue and LLM are adapters.
3. **Assume every request and event arrives twice.** Idempotency key on money and other
   non-idempotent endpoints, deduplication on event id, and an outbox when you write to the
   database and publish.
4. **Filter every data access** by the authenticated principal and tenant. Deny by default.
5. **Contended or money paths** take a row lock or a version check, and the invariant is also a
   database constraint.
6. **Migrations** are additive and reversible: expand, backfill in batches, then contract in a later
   release. Before destructive DDL, confirm the data, the backup and the rollback, or stop.
7. **Every remote call and query has a timeout.** Retry only idempotent operations, with a limit,
   backoff and jitter.
8. **Add a queue, cache or datastore only for a measured need.**

Use security-agent for auth, secrets, crypto, payments, personal data or file uploads. Finish by
running the build and tests and pasting the result. Report partial work as partial.

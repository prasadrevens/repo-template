# knowledge/data-layer.md — schema, queries, transactions, migrations

Model around ACCESS PATTERNS (list the real queries first), not ER purity. Normalize by default;
denormalize deliberately for a measured read bottleneck (keep copies in sync via triggers/app/
outbox).
Indexing (Postgres): B-tree default; GIN (JSONB/arrays/FTS); GiST (geo/ranges); vector (pgvector
HNSW/IVFFlat). Index the query paths, not every column; watch composite index leftmost-prefix and
unused indexes. Every index taxes writes.
Transactions & isolation: pick per txn (Read Committed/Repeatable Read/Serializable); keep a txn
inside ONE aggregate; row locks (SELECT ... FOR UPDATE) or optimistic concurrency (version column)
on contended & money paths (TOCTOU defense). Constraints (FK/unique/check) live in the DB.
N+1: batch/join; never a query per row in a loop.
Pooling: connection pool sized via Little's Law (concurrency = RPS × latency); PgBouncer at scale;
Postgres connection ceilings are real.
Migrations: additive first (nullable/defaulted columns); split destructive changes across releases
(expand → migrate/backfill → contract); decouple migration from deploy; ALWAYS reversible + a
rollback. Before any destructive DDL/reset: data? backup? rollback? — STOP if unknown. Backfill
batched/throttled/resumable/idempotent, never one unbounded UPDATE on a hot table.

# knowledge/workflow.md — PRD/BRD → design, estimation, decisions, right-sizing

## PRD/BRD → DESIGN (order matters; never skip to the diagram)
1) Extract FRs (user actions) + NFRs (the real drivers): availability (each nine costs), latency
p50/p95/p99, throughput, consistency per-operation, durability, compliance, retention, cost.
Scope out v1. Clarify only irreversible ambiguities before designing.
2) Capacity estimate (show math): DAU→req/day→avg→PEAK RPS (2-10× avg); READ:WRITE ratio (most
design-shaping); storage; bandwidth; cache working set; concurrency via Little's Law.
3) Sequence: API/contract first → domain model (bounded contexts, aggregates) → data model around
real queries → HLD boxes(each justified) → deep-dive the dominating NFR → scaling ladder →
cross-cutting (resilience/perf/observability/security/cost).

## REFERENCE NUMBERS (memorize)
Latency: L1~1ns · mem~100ns · SSD read~100us · intra-region RTT~0.5ms · disk seek~1-10ms ·
cross-region RTT~50-150ms (5 serial cross-region hops = ~0.5s pure network — design them out).
Postgres tuned: thousands simple TPS / hundreds-low-thousands complex; replicas scale reads.
Redis ~100k+ ops/s/node. Worked: 1M DAU × 10 actions = 10M/day ≈ 116 avg RPS ≈ 350-1200 peak — a
MODEST load; stateless app + Postgres(+replicas) + Redis handles it. 1M DAU does NOT need
Kafka+Cassandra+microservices — that's over-engineering.

## DECISION FRAMEWORK (ADR per fork)
DECISION / CONTEXT (cite numbers) / OPTIONS (each: pros·cons·cost-ops) / CHOICE + WHY (which NFR
it best meets, tradeoff accepted) / REVERSIBILITY (Type1/2) / REVISIT TRIGGER (measured condition).
Rubric: meets hard NFRs? → simplest that does? → lowest ops+cost? → best reversibility? → team
familiarity. Ties → the more boring, more reversible option. Always present chosen + one alternative.

## RIGHT-SIZING (anti-over-engineering)
YAGNI with a seam (build the interface, not the distributed system). Monolith-first (modular);
extract a service only on a specific forcing function (independent scale/deploy/ownership/fault).
Boring DB first (Postgres does JSON/FTS/geo/queue/vector). Sync first; async where it buys
decoupling/leveling/retries/off-path. Cache last, for a measured reason. Smell test: "what
requirement forces this?" — if the answer is "scale someday," cut it + note the trigger.
COUNTER-BALANCE: still get the irreversible axes right for the target scale in v1 (tenancy, keys,
bounded-context boundaries, public contracts).

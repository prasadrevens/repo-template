# knowledge/concepts.md — the concept library (taught with the WHY)

QUANTITATIVE LAWS: Little's Law L=λ×W (size pools/replicas: concurrency = RPS×latency); Amdahl/USL
(scale by REMOVING coordination, not just adding nodes); CAP (partition → C or A); PACELC (even
without partition, latency vs consistency — choose per op); Conway (org shape → system shape);
Gall (complex-that-works grows from simple-that-works); Hyrum (every observable behavior gets
depended on → explicit contracts); tail latency/p99 (the mean lies; fan-out latency = slowest of N).
SOFTWARE CRAFT: coupling/cohesion (the master metric); SOLID (SRP/OCP/LSP/ISP/DIP); information
hiding (modularize around what changes); composition>inheritance; DRY removes knowledge not
coincidental similarity. DDD: ubiquitous language, BOUNDED CONTEXTS (the correct seams for modules
today/services later — irreversible), AGGREGATES (one consistency/lock boundary per txn), context
map + anti-corruption layer. Codebase style: HEXAGONAL/ports-adapters (pure core, IO at edges,
DIP made concrete) — the default; screaming architecture (package by domain).
DATA: model around access patterns; normalize default / denormalize for measured reads; indexing
(B-tree/GIN/GiST/vector); isolation levels; polyglot persistence is a cost not a badge.
COMMS: REST/gRPC/GraphQL; queue vs pub/sub vs streaming; sync when caller needs it now & fast, async
when slow/retryable/decoupled (cost = eventual consistency + delivery semantics).
DISTRIBUTION: statelessness (#1 scaling property); LB; CDN; cache tiers + invalidation; replicas +
lag; partition/shard late, avoid hot keys.
CONSISTENCY/DELIVERY: CAP/PACELC per op; exactly-once EFFECT via idempotency on at-least-once;
outbox for dual-write; saga (not 2PC) across services.
RESILIENCE: timeouts everywhere; retries+backoff+jitter+budget; circuit breaker/bulkhead/load
shedding; graceful degradation; cascading-failure dynamics; SLIs/SLOs/error budgets.
PERFORMANCE: latency vs throughput (Little links them); measure p95/p99; cut serial hops;
cache/precompute/async; queueing intuition (util→100% ⇒ latency→∞; target ~60-70%).
CONCURRENCY: threads+locks vs CSP (Go) vs async event-loop vs actors; bugs = races/deadlock/TOCTOU/
thundering-herd; prefer immutability + confinement.
EVOLUTION: parallel change (expand/migrate/contract); zero-downtime migrations; strangler; flags.
TESTING AS DESIGN: pyramid; contract tests; property tests; testing in prod (canary/shadow/flags).
OBSERVABILITY: RED + USE; tracing; alert on SLO burn. BUY vs BUILD: managed for non-differentiators.

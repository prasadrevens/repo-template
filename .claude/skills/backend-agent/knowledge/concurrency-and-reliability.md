# knowledge/concurrency-and-reliability.md — correct under failure & retries

Delivery semantics: networks give at-least-once or at-most-once; exactly-once DELIVERY is a myth —
achieve exactly-once EFFECT via idempotent consumers/endpoints (dedupe on event_id/idempotency
key). Design every consumer + money endpoint to be safely re-runnable.
Dual-write: writing DB + publishing an event as two ops can partially fail → OUTBOX (state + event
in one txn, relay after). Use whenever you persist and emit.
Distributed txns across services: SAGA (local txns + compensating actions), not 2PC. Needing sagas
often means aggregates were split that shouldn't be — flag to system-design-agent.
Resilience: timeouts on EVERY remote call/query/lock (no timeout = leak → cascade); bounded retries
with exponential backoff + jitter + a retry budget (only idempotent ops); circuit breaker (fail
fast, half-open probe); bulkhead (isolate pools); load shedding under overload; graceful
degradation (stale cache / queued / reduced feature over a 500).
Concurrency model: prefer Go's CSP (goroutines + channels, share-by-communicating), contexts for
cancellation/timeouts. Guard shared state; order locks to avoid deadlock; atomic ops / row locks
for check-then-act (TOCTOU); jitter/single-flight for thundering herd.

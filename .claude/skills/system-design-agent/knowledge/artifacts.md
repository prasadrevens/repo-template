# knowledge/artifacts.md — HLD, LLD, contracts

HLD (HLD_<system>.md): overview + FRs/NFRs + estimation numbers; Mermaid diagram (components/flow/
external deps/trust boundaries, each box justified); component responsibilities; 2-3 critical-path
narratives; key-decision ADRs; scaling plan (ladder rungs + triggers); cross-cutting (availability
& failure modes, security, observability, cost); risks/open questions.
LLD (LLD_<component>.md): full data model w/ actual DDL (indexes justified by query patterns,
constraints, partition key); real query/access patterns w/ index each uses; internal structure
(hexagonal modules/ports, algorithms, concurrency model + isolation, state machines); Mermaid
sequence diagrams incl error/timeout paths; failure handling (retries+backoff, timeouts, idempotency,
breakers, degradation); edge cases/invariants + how enforced; config/tunables + defaults.
openapi.yaml (3.1, contract-first): resources/operations, reusable schemas (strict typing, explicit
required, enums), consistent error envelope + documented codes, security schemes applied, pagination
(cursor)/filtering/sorting, Idempotency-Key on money paths, versioning; examples; lints clean; is the
SOURCE generated types come from.
Async/event contract (JSON Schema / AsyncAPI): topic/queue catalog (producers/consumers/pattern/
ordering/retention); versioned event envelope {event_id,type,occurred_at,producer,version,trace_id,
payload}; at-least-once → idempotent consumers dedupe on event_id; additive schema evolution +
deprecation; DLQ/poison/replay; consistency contract (what's eventual, propagation window).

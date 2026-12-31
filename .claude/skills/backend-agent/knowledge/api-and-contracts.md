# knowledge/api-and-contracts.md — contract-first API implementation

Contract is the boundary: author/consume openapi.yaml (or proto) FIRST; generate server
stubs/types + the client's types from it; never hand-type shapes alongside. If the contract is
wrong, fix the contract and report — don't silently diverge.
REST design: resources + proper verbs/status codes; model state transitions not RPC verbs; make
operations idempotent where possible (PUT/DELETE naturally; POST via idempotency keys).
Validation: validate every request against the schema at the boundary (the contract is a security
boundary, not just docs); reject unknown fields (no mass assignment); cap request size.
Errors: one consistent error envelope; documented codes (400/401/403/404/409/422/429/5xx);
generic client messages, details to logs.
Cross-cutting: cursor pagination at scale; filtering/sorting conventions; per-route rate limits;
Idempotency-Key header on money/non-idempotent paths; versioning strategy decided up front
(additive changes only within a version — Hyrum's Law).
gRPC (internal, low-latency/streaming): protobuf-typed; keep the same validation + authz rigor.

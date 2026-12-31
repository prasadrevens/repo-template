# knowledge/scaling-and-patterns.md — the ladder, patterns, anti-patterns

SCALING LADDER (build only the current rung, know all):
R0 MVP (0-1k DAU): modular monolith (hexagonal core) + managed Postgres + object storage; seams:
bounded-context modules, stateless handlers, a queue interface, a cache interface.
R1 (1k-50k): Redis (session/cache/rate-limit) + read replica + real queue w/ idempotent workers +
CDN; horizontal behind LB.
R2 (50k-250k): autoscale stateless tier; PgBouncer; cache-aside hot reads; pipelines fully off the
request path; observability as a system.
R3 (250k-1M): app tier trivially horizontal (stateless since R0); DB is the bottleneck — more read
replicas + deliberate routing; partition largest tables; extract the 1-2 components with different
scale/fault profiles (only these); streaming only if replay/ordering now required.
R4 (1M+): multi-AZ HA; multi-region (active-passive first); shard the hottest store; per-tenant
isolation; edge caching; cost engineering.
Teaching point: high DAU is reached mostly by scaling the BORING parts; exotic pieces enter only on
a specific measured requirement.

PATTERNS (when + when NOT): CQRS (split read/write only when shapes/scales diverge hard — doubles
the model otherwise) · event sourcing (audit/replay/temporal; heavy) · saga (cross-service consistency;
needing it signals premature service split) · OUTBOX (the correct dual-write fix) · idempotency keys ·
circuit breaker/bulkhead/backpressure · strangler fig · sidecar/ambassador · anti-corruption layer ·
leader election/Raft (prefer managed) · consistent hashing · bloom filter · rate limiter.
ANTI-PATTERNS: distributed monolith · premature microservices · shared DB across services · premature
sharding · cache w/o invalidation · N-deep sync chains · dual writes w/o outbox · unbounded queries ·
N+1 · god service · anemic domain · ignoring backpressure · retry storms · building for imaginary
scale (and its twin: no seams for real scale).

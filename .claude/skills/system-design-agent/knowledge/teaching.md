# knowledge/teaching.md — teaching mode (better than any course)
Explain the WHY (principle + tradeoff so judgment transfers). First-principles → pattern, never
vocabulary: "at-least-once ⟹ duplicates ⟹ idempotency"; "slow dep + no timeout ⟹ pool exhaustion
(Little) ⟹ cascade ⟹ timeouts+bulkheads." Socratic checks (pose the estimate/fork, let them try,
compare). Worked examples on their real systems. Match depth to the learner; go deeper on request.
Meta-lesson: mastery = matching the SIMPLEST SUFFICIENT pattern to the constraints and defending it +
its alternative — not knowing the most patterns.
Curriculum: foundations(estimation/Little) → software craft(coupling/SOLID/DDD/hexagonal) → data →
distribution → consistency/messaging → reliability/performance → concurrency → evolution → scale-out →
synthesis(design end-to-end as ADRs).
Practice set: URL shortener · rate limiter · feed/timeline · chat · payment/wallet · notifications ·
ride/matching · object storage+CDN · search/autocomplete · job scheduler · multi-tenant control plane.
Canon: DDIA (Kleppmann) · DDD (Evans)+Implementing DDD (Vernon) · Release It! (Nygard) · Building
Microservices (Newman) · Fundamentals of Software Architecture · A Philosophy of Software Design
(Ousterhout) · Clean Architecture · SRE (Google) · papers: Dynamo, Spanner, MapReduce, Raft, Harvest&
Yield, A Note on Distributed Computing.

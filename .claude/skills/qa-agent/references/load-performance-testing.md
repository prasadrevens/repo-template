# Load & Performance Testing — does it stay correct *and fast* under load

Correctness and performance are different axes. A perfectly correct service that falls over at 50
concurrent users is a failed product. Performance testing answers: how does latency, throughput,
and error rate behave as load rises, and where does it break?

> **SAFETY FIRST.** Load tests generate real traffic and can degrade or take down whatever they
> hit. **Never** run load against production or a shared environment without explicit confirmation
> of the target and its blast radius. Default to a dedicated staging environment sized like prod.
> Start low and short, scale up. Confirm backups/rollback before anything that could affect real
> data. This rule overrides speed and convenience.

## The test types (same tool, different shapes of load)

- **Load test** — expected/peak concurrency, sustained. "Does it meet SLOs at the traffic we
  expect?" Baseline for every release.
- **Stress test** — push *past* expected load until it breaks. Find the ceiling and observe *how*
  it fails: graceful degradation (slower, still correct, sheds load) vs falling over (errors, data
  corruption, no recovery). You want to know the breaking point *before* a traffic spike finds it.
- **Spike test** — sudden burst (0 → high instantly). Simulates a launch, a viral moment, a
  thundering-herd retry. Tests autoscaling reaction and whether the system recovers after.
- **Soak / endurance test** — moderate load for a long time (hours). Catches what short tests
  miss: memory leaks, connection-pool exhaustion, disk filling, slow degradation, resource leaks
  that only show over time.
- **Volume test** — large *data* (big payloads, huge tables) rather than many users.

## Measure the right numbers

- **Latency percentiles, not the mean.** The mean hides the tail; users feel the tail. Report
  **p50/p90/p95/p99** and **max**. A 50ms mean with a 3s p99 means 1% of requests are miserable —
  and under load that 1% grows. Decisions live at p95/p99.
- **Throughput** — requests/sec the system actually sustains. Rises with load until saturation,
  then plateaus or drops.
- **Error rate** — % of requests failing (transport errors + HTTP 5xx/4xx-where-unexpected). The
  first thing to spike when a system saturates.
- **Saturation / resource use** — CPU, memory, connection pools, DB load on the *target* (watch
  the server metrics, not just the client). The bottleneck is usually here.
- **Concurrency at which behavior changes** — the knee of the curve where latency starts climbing.

## Define SLOs before you test (so the test has a verdict)

An SLI is the measurement (p95 latency, error rate); an SLO is the target (p95 < 300ms, errors <
0.5% at 200 RPS). Without an SLO a load test just produces numbers; with one it produces
**pass/fail**. Set SLOs from real product requirements, then gate on them.

## Using the bundled runner

`scripts/load_test.py` is a real, dependency-free load tester (stdlib threads + urllib): concurrent
workers, duration or request-count, ramp-up, full percentile stats, and **SLO gating** (exits
non-zero if p95/error-rate exceed thresholds), so it works as a release gate anywhere with no
`pip install`.

```bash
# Load: 50 concurrent, 60s, gate on SLOs
python scripts/load_test.py https://staging.example.com/api/search \
    -c 50 -d 60 --ramp 10 --slo-p95 400 --slo-error-rate 0.5

# Stress: raise -c across runs until latency/errors blow up; note the breaking concurrency
python scripts/load_test.py https://staging.example.com/api/search -c 200 -d 30

# Spike: instant burst, no ramp
python scripts/load_test.py https://staging.example.com/ -c 300 -d 20 --ramp 0

# Soak: moderate load, long duration — watch server memory over the run
python scripts/load_test.py https://staging.example.com/api/feed -c 30 -d 3600

# POST with a JSON body
python scripts/load_test.py https://staging.example.com/api/echo -c 40 -n 5000 \
    --method POST --header "Content-Type: application/json" --body '{"q":"x"}'
```

Method: **ramp up** (don't slam from cold — `--ramp` staggers worker start so you see the curve,
not just the endpoint). Start with a short low-concurrency run to confirm the target and the
assertions, then scale duration/concurrency. Always watch the **server-side** metrics during the
run — the client tells you symptoms; the server tells you the cause.

## When to graduate to a dedicated tool

`load_test.py` is ideal for a fast baseline, CI SLO-gating, and simple HTTP endpoints. Move up when
you need:

- **k6** (Grafana) — scripted scenarios in JS, think-time, ramping stages, thresholds, rich
  metrics, cloud execution. The modern default for serious HTTP/gRPC/WebSocket load. Great for CI.
- **Locust** — load scenarios in Python (fits a Python shop), distributed, web UI, models user
  behavior with tasks and wait-times. Good when you want realistic user journeys, not just one URL.
- **Gatling** — high-throughput (JVM/Scala DSL), excellent HTML reports, strong for very high load
  from one box.
- **JMeter** — mature, GUI-driven, protocol breadth (JDBC, JMS, etc.), big plugin ecosystem;
  heavier, but the go-to when you need protocols beyond HTTP.

Reach for these when you need multi-step scenarios with think-time, weighted user mixes,
distributed generation for very high RPS, or protocol coverage `load_test.py` doesn't have.

## Open vs closed load models (why your numbers can mislead)

- **Closed model** (fixed number of workers each looping — what `load_test.py` does): concurrency
  is capped, so if the server slows, the *offered* rate drops too. Good for "N users hammering".
- **Open model** (requests arrive at a fixed *rate* regardless of responses — k6 arrival-rate,
  Gatling injection): models real internet traffic where users keep arriving even as the system
  slows, which is what actually causes cascading collapse. Use an open model to test overload
  behavior realistically. Know which model you're using — they produce very different tail numbers.

## Reading results & finding the bottleneck

1. **Latency climbs, throughput plateaus, errors start** → saturation. Find *what* saturated: CPU
   (compute-bound), memory (GC/leak), connection pool (too few DB/HTTP connections — a super common
   one), DB (slow queries under concurrency, lock contention), or a downstream dependency.
2. **Bad tail, fine mean** → queuing/contention: a shared lock, a single-threaded section, an
   undersized pool. Requests wait in line.
3. **Errors before latency** → a hard limit (rate limiter, max connections, OOM kills).
4. **Degrades over a soak but fine short-term** → a leak (memory, connections, file descriptors).

Fix the bottleneck (index the query, size the pool, add caching, scale the tier), then re-run and
compare against the SLO. Performance work is iterative: measure → find the constraint → relieve it
→ measure again.

## Pipeline placement

Load/perf runs at the **pre-deploy** tier against staging (off the critical path), gated on SLOs.
Keep a lightweight smoke-level latency check post-deploy. Don't put a full load test on the
pre-commit path — it's minutes and needs a real target.

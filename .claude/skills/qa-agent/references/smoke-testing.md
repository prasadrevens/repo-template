# Smoke Testing — the fastest, cheapest gate

A smoke test doesn't prove correctness — it proves the system is **alive and not obviously
broken**: the server responds, the critical endpoints return sane statuses, the homepage contains
what it should. It's the first thing to run after a deploy and the last check before calling a
release healthy. The whole value is speed and breadth-of-shallow-coverage: catch the "the whole
thing is down / misconfigured / 500-ing" class of failure in seconds.

Named for hardware: power it on and see if it smokes.

## What belongs in a smoke suite

Pick the few checks that, together, mean "the app is fundamentally up":

- **Health/readiness endpoint** returns 200 and the expected body (`{"status":"ok"}`).
- **Homepage / entry point** loads (200) and contains a known string (a heading, "Sign in").
- **A couple of critical API endpoints** return their expected status (a public `GET` → 200; a
  protected endpoint without auth → 401, which also confirms auth is wired, not bypassed).
- **A critical downstream is reachable** if the app exposes that in its health check (DB, cache).
- **Latency is sane** — a health check taking 5 seconds is a red flag even at 200.

Keep it small. A smoke suite that takes minutes has become a regression suite; that's a different
tier. Smoke = seconds.

## Liveness vs readiness (know which you're checking)

- **Liveness** — "is the process alive?" If it fails, restart the instance.
- **Readiness** — "can it serve traffic?" (dependencies connected, warmed up). If it fails, take
  it out of the load balancer but don't kill it.

A good health endpoint distinguishes them. Post-deploy smoke should hit **readiness** — a
just-deployed instance can be alive but not yet ready.

## Using the bundled runner

`scripts/smoke_check.py` needs nothing installed (stdlib only), so it works before any framework
exists and in any environment, and it **exits non-zero on failure** so it drops straight into CI
or a deploy step.

Quick one-off:
```bash
python scripts/smoke_check.py --url https://staging.example.com/health \
    --expect-status 200 --expect-json-key status --max-ms 800
```

A real suite (recommended) — write `smoke.json` and version it under `.qa/suites/`:
```json
{
  "base_url": "https://staging.example.com",
  "default_max_ms": 1500,
  "checks": [
    {"name": "readiness", "path": "/health/ready", "status": 200, "json_key": "status"},
    {"name": "homepage",  "path": "/",             "status": 200, "text": "Sign in"},
    {"name": "api ping",  "path": "/api/v1/ping",  "status": 200},
    {"name": "auth guard","path": "/api/v1/me",    "status": 401}
  ]
}
```
```bash
python scripts/smoke_check.py --suite .qa/suites/smoke.json --retries 3 --retry-wait 2
```
`--retries` matters right after a deploy: the app may still be warming up, so retry a few times
before declaring failure. `--insecure` only for internal/self-signed staging. `--header` (repeat)
to pass an auth token if a check needs one.

## Where smoke runs in the pipeline

- **On-change / pre-commit:** a *local* smoke against a dev server — "did I break the app booting?"
- **Post-deploy (the big one):** immediately after deploying to any environment, smoke the real
  target. **If it fails, halt the rollout / roll back** — this is the check that catches a bad
  config or a broken build before users do. Wire it as a required step: `smoke_check.py ... ||
  rollback`.
- **Canary/blue-green:** smoke the new version before shifting traffic to it.

## Synthetic monitoring (smoke that never stops)

Post-deploy smoke is a point-in-time check; **synthetic monitoring** runs the same shallow checks
continuously against production (every minute or few) from outside, so you learn the site is down
before customers report it. The same `smoke.json` philosophy applies — hit health + critical
paths, alert on failure/latency. Run `smoke_check.py` on a schedule (cron/CI-scheduled job) as a
zero-dependency synthetic monitor, or use a hosted service (Checkly, Pingdom, UptimeRobot,
cloud provider synthetics) for global probes and alerting. Keep synthetic checks **read-only**
against prod — never mutate production data from a monitor.

## Smoke vs the other levels

| | Depth | Speed | Runs |
|---|---|---|---|
| Smoke | "is it up?" | seconds | post-deploy, continuously |
| Regression (unit/integration/E2E) | "is it correct?" | minutes+ | pre-merge / pre-deploy |
| Load | "is it fast under load?" | minutes | pre-deploy |

If a smoke check needs assertions about business logic, it's outgrown smoke — move that check into
the functional/E2E suite and keep smoke shallow.

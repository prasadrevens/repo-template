#!/usr/bin/env python3
"""
load_test.py — A real, dependency-free load & performance tester.

Load testing answers a different question than functional testing: not "is it correct?" but
"does it stay correct and fast under N concurrent users?" This harness drives concurrent traffic
at a target, measures latency distribution (mean is a lie — you need p95/p99), throughput, and
error rate, and can fail against an SLO so it works as a release gate. It uses only the standard
library (`urllib` + threads), so it runs anywhere with no `pip install`.

  *** SAFETY — READ THIS ***
  Load testing generates real traffic and can degrade or take down whatever you point it at.
  NEVER run this against production or any shared environment without explicit confirmation of
  the target and its blast radius. Default to a local or dedicated staging target. Start with
  low concurrency and short duration, then scale up. You are responsible for what you hit.

Test types (all via the same tool, different settings):
  - Load    : expected concurrency, sustained         (e.g. -c 50 -d 60)
  - Stress  : ramp beyond expected until it breaks     (raise -c across runs)
  - Spike   : sudden burst                             (high -c, short -d, --ramp 0)
  - Soak    : moderate load for a long time            (moderate -c, large -d) to catch leaks

Usage:
    python load_test.py https://staging.example.com/api/health -c 20 -d 30
    python load_test.py https://staging.example.com/api/echo -c 50 -n 5000 \
        --method POST --header "Content-Type: application/json" --body '{"ping":true}'
    python load_test.py https://staging.example.com/ -c 30 -d 60 --ramp 10 \
        --slo-p95 500 --slo-error-rate 1.0            # exit non-zero if p95>500ms or errors>1%

Key flags:
  -c/--concurrency N   concurrent workers (default 10)
  -d/--duration S      run for S seconds        (use this OR -n)
  -n/--requests N      stop after N requests total
  --ramp S             ramp workers up over S seconds (gentler start; default 0)
  --method, --header (repeatable), --body, --timeout, --insecure
  --slo-p95 MS         fail if p95 latency exceeds MS
  --slo-error-rate P   fail if error rate exceeds P percent
  --json               emit JSON

Dependency-free (stdlib only).
"""
import argparse
import json
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request


class Worker(threading.Thread):
    def __init__(self, wid, url, method, headers, body, timeout, ctx,
                 stop_event, start_at, counter, cap, lock):
        super().__init__(daemon=True)
        self.wid = wid
        self.url = url
        self.method = method
        self.headers = headers
        self.body = body.encode("utf-8") if body else None
        self.timeout = timeout
        self.ctx = ctx
        self.stop_event = stop_event
        self.start_at = start_at          # monotonic time to begin (for ramp-up)
        self.counter = counter            # shared [int] request counter (count mode)
        self.cap = cap                    # total request cap or None (duration mode)
        self.lock = lock
        self.latencies = []               # ms, successful+error responses (got a status)
        self.errors = 0                   # transport errors (no status: timeout/refused/etc.)
        self.status_counts = {}

    def _one(self):
        req = urllib.request.Request(self.url, data=self.body, method=self.method,
                                     headers=self.headers)
        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout, context=self.ctx) as resp:
                resp.read()
                code = resp.getcode()
        except urllib.error.HTTPError as e:
            try:
                e.read()
            except Exception:
                pass
            code = e.code
        except Exception:
            self.errors += 1
            return
        ms = (time.perf_counter() - t0) * 1000
        self.latencies.append(ms)
        self.status_counts[code] = self.status_counts.get(code, 0) + 1

    def run(self):
        # ramp-up: wait until this worker's scheduled start time
        delay = self.start_at - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        while not self.stop_event.is_set():
            if self.cap is not None:
                with self.lock:
                    if self.counter[0] >= self.cap:
                        return
                    self.counter[0] += 1
            self._one()


def percentile(sorted_vals, p):
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    k = (len(sorted_vals) - 1) * (p / 100.0)
    lo = int(k)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = k - lo
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * frac


def parse_headers(header_list):
    out = {}
    for h in header_list or []:
        if ":" in h:
            k, v = h.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def run_load(url, concurrency, duration, requests_cap, ramp, method, headers, body,
             timeout, insecure):
    ctx = None
    if insecure:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

    stop_event = threading.Event()
    counter = [0]
    lock = threading.Lock()
    now = time.monotonic()
    workers = []
    for i in range(concurrency):
        # stagger starts across the ramp window
        start_at = now + (ramp * (i / concurrency)) if ramp > 0 else now
        w = Worker(i, url, method, headers, body, timeout, ctx,
                   stop_event, start_at, counter, requests_cap, lock)
        workers.append(w)

    wall_start = time.perf_counter()
    for w in workers:
        w.start()

    if requests_cap is None:
        # duration mode: sleep total window (ramp + steady), then stop
        time.sleep(ramp + duration)
        stop_event.set()
    else:
        # count mode: wait for workers to hit the cap (with a safety ceiling)
        ceiling = wall_start + (duration if duration else 3600)
        while any(w.is_alive() for w in workers):
            with lock:
                done = counter[0] >= requests_cap
            if done or time.perf_counter() > ceiling:
                stop_event.set()
                break
            time.sleep(0.05)

    for w in workers:
        w.join(timeout=timeout + 2)
    wall = time.perf_counter() - wall_start

    latencies = []
    errors = 0
    status_counts = {}
    for w in workers:
        latencies.extend(w.latencies)
        errors += w.errors
        for k, v in w.status_counts.items():
            status_counts[k] = status_counts.get(k, 0) + v

    latencies.sort()
    total_responses = len(latencies)
    # "bad" = transport errors + any HTTP status >= 400
    http_errors = sum(v for k, v in status_counts.items() if isinstance(k, int) and k >= 400)
    total_attempts = total_responses + errors
    bad = errors + http_errors
    error_rate = (100.0 * bad / total_attempts) if total_attempts else 0.0
    throughput = (total_attempts / wall) if wall > 0 else 0.0

    return {
        "target": url,
        "concurrency": concurrency,
        "ramp_seconds": ramp,
        "wall_seconds": round(wall, 2),
        "total_requests": total_attempts,
        "responses_with_status": total_responses,
        "transport_errors": errors,
        "http_error_responses": http_errors,
        "error_rate_percent": round(error_rate, 3),
        "throughput_rps": round(throughput, 1),
        "latency_ms": {
            "min": round(latencies[0], 1) if latencies else 0.0,
            "mean": round(sum(latencies) / total_responses, 1) if total_responses else 0.0,
            "p50": round(percentile(latencies, 50), 1),
            "p90": round(percentile(latencies, 90), 1),
            "p95": round(percentile(latencies, 95), 1),
            "p99": round(percentile(latencies, 99), 1),
            "max": round(latencies[-1], 1) if latencies else 0.0,
        },
        "status_distribution": {str(k): v for k, v in sorted(status_counts.items(), key=lambda x: str(x[0]))},
    }


def check_slo(result, slo_p95, slo_error_rate):
    breaches = []
    if slo_p95 is not None and result["latency_ms"]["p95"] > slo_p95:
        breaches.append(f"p95 {result['latency_ms']['p95']}ms > SLO {slo_p95}ms")
    if slo_error_rate is not None and result["error_rate_percent"] > slo_error_rate:
        breaches.append(f"error rate {result['error_rate_percent']}% > SLO {slo_error_rate}%")
    return breaches


def print_human(r, breaches):
    L = r["latency_ms"]
    print(f"Load test: {r['target']}")
    print(f"  concurrency {r['concurrency']}  ramp {r['ramp_seconds']}s  "
          f"wall {r['wall_seconds']}s\n")
    print(f"  Requests     : {r['total_requests']}  ({r['throughput_rps']} req/s)")
    print(f"  Errors       : {r['transport_errors']} transport + "
          f"{r['http_error_responses']} HTTP>=400  =>  {r['error_rate_percent']}%")
    print(f"  Latency (ms) : min {L['min']}  mean {L['mean']}  p50 {L['p50']}  "
          f"p90 {L['p90']}  p95 {L['p95']}  p99 {L['p99']}  max {L['max']}")
    print(f"  Status codes : {r['status_distribution']}")
    if breaches:
        print("\n>> SLO BREACHED:")
        for b in breaches:
            print(f"     - {b}")
        print(">> Treat as a failing performance gate.")
    print("\nReminder: mean latency hides tail pain — decisions live at p95/p99. If the tail is "
          "bad but the mean is fine, you have a queuing or contention problem under load.")


def main():
    ap = argparse.ArgumentParser(description="Dependency-free load / performance tester.")
    ap.add_argument("url", help="target URL")
    ap.add_argument("-c", "--concurrency", type=int, default=10)
    ap.add_argument("-d", "--duration", type=float, default=0, help="run for N seconds (or use -n)")
    ap.add_argument("-n", "--requests", type=int, default=0, help="stop after N total requests")
    ap.add_argument("--ramp", type=float, default=0, help="ramp workers up over N seconds")
    ap.add_argument("--method", default="GET")
    ap.add_argument("--header", action="append", default=[])
    ap.add_argument("--body", default=None)
    ap.add_argument("--timeout", type=float, default=15)
    ap.add_argument("--insecure", action="store_true", help="skip TLS verify (internal/staging only)")
    ap.add_argument("--slo-p95", type=float, default=None, help="fail if p95 latency > this (ms)")
    ap.add_argument("--slo-error-rate", type=float, default=None, help="fail if error rate > this (%%)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if not args.duration and not args.requests:
        args.duration = 10  # sensible default: 10s

    requests_cap = args.requests if args.requests else None
    headers = parse_headers(args.header)

    result = run_load(
        url=args.url, concurrency=args.concurrency, duration=args.duration,
        requests_cap=requests_cap, ramp=args.ramp, method=args.method.upper(),
        headers=headers, body=args.body, timeout=args.timeout, insecure=args.insecure,
    )
    breaches = check_slo(result, args.slo_p95, args.slo_error_rate)

    if args.json:
        out = dict(result)
        out["slo_breaches"] = breaches
        out["slo_passed"] = not breaches
        print(json.dumps(out, indent=2))
    else:
        print_human(result, breaches)

    sys.exit(1 if breaches else 0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
smoke_check.py — "Is it even up?" — the fastest, cheapest test gate there is.

A smoke test doesn't prove the app is correct; it proves the app is *alive and not obviously
broken* — the server responds, the critical endpoints return sane status codes, the homepage
contains the words it should. It's the first thing to run after a deploy and the last line of
defense before declaring a release healthy. This runner needs nothing installed (stdlib
`urllib` only), so it works in any environment and even before a test framework exists.

It exits non-zero if any check fails, so you can drop it straight into CI or a post-deploy step:

    python smoke_check.py --url https://staging.example.com/health || rollback

Modes:
  1) Quick single/multi URL:
       python smoke_check.py --url https://example.com/health --url https://example.com/api/ping
       python smoke_check.py --url https://example.com --expect-status 200 --expect-text "Welcome"
       python smoke_check.py --url https://example.com/api/health --expect-json-key status --max-ms 800

  2) A suite from a JSON file (recommended for real projects):
       python smoke_check.py --suite smoke.json
     where smoke.json is:
       {
         "base_url": "https://staging.example.com",
         "default_max_ms": 1500,
         "checks": [
           {"name": "health",   "path": "/health",        "status": 200, "json_key": "status"},
           {"name": "homepage", "path": "/",              "status": 200, "text": "Sign in"},
           {"name": "api ping", "path": "/api/v1/ping",   "status": 200},
           {"name": "auth 401", "path": "/api/v1/me",     "status": 401}
         ]
       }

Common flags: --timeout <s> (per request, default 10), --insecure (skip TLS verify — use only
for internal/self-signed staging), --header "K: V" (repeatable), --retries N (retry a failing
check, useful right after a deploy while the app warms up).

Dependency-free (stdlib only).
"""
import argparse
import json
import ssl
import sys
import time
import urllib.error
import urllib.request


def do_request(url, method="GET", headers=None, timeout=10, insecure=False):
    """Return (status, elapsed_ms, body_text, error)."""
    headers = headers or {}
    req = urllib.request.Request(url, method=method, headers=headers)
    ctx = None
    if insecure:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            body = resp.read(200000).decode("utf-8", errors="ignore")
            elapsed = (time.perf_counter() - start) * 1000
            return resp.getcode(), elapsed, body, None
    except urllib.error.HTTPError as e:
        # An HTTP error is still a real response with a status code (e.g. 401/404/500).
        elapsed = (time.perf_counter() - start) * 1000
        try:
            body = e.read(200000).decode("utf-8", errors="ignore")
        except Exception:
            body = ""
        return e.code, elapsed, body, None
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return None, elapsed, "", f"{type(e).__name__}: {e}"


def evaluate(check, status, elapsed_ms, body, err):
    """Return (passed: bool, reasons: list[str])."""
    reasons = []
    if err:
        return False, [f"request failed: {err}"]

    want_status = check.get("status")
    if want_status is not None and status != want_status:
        reasons.append(f"status {status} (expected {want_status})")

    want_text = check.get("text")
    if want_text and want_text not in body:
        reasons.append(f"body missing expected text {want_text!r}")

    not_text = check.get("not_text")
    if not_text and not_text in body:
        reasons.append(f"body contains forbidden text {not_text!r}")

    json_key = check.get("json_key")
    if json_key:
        try:
            data = json.loads(body)
            if json_key not in data:
                reasons.append(f"JSON missing key {json_key!r}")
        except Exception:
            reasons.append("response is not valid JSON (expected a JSON body)")

    max_ms = check.get("max_ms")
    if max_ms is not None and elapsed_ms > max_ms:
        reasons.append(f"slow: {elapsed_ms:.0f}ms > {max_ms}ms budget")

    return (len(reasons) == 0), reasons


def build_checks_from_args(args):
    checks = []
    for u in args.url:
        checks.append({
            "name": u,
            "url": u,
            "status": args.expect_status,
            "text": args.expect_text,
            "json_key": args.expect_json_key,
            "max_ms": args.max_ms,
        })
    return checks, {}


def load_suite(path):
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    base = data.get("base_url", "").rstrip("/")
    default_max = data.get("default_max_ms")
    default_headers = data.get("headers", {})
    checks = []
    for c in data.get("checks", []):
        url = c.get("url") or (base + c.get("path", ""))
        checks.append({
            "name": c.get("name", url),
            "url": url,
            "method": c.get("method", "GET"),
            "status": c.get("status", 200),
            "text": c.get("text"),
            "not_text": c.get("not_text"),
            "json_key": c.get("json_key"),
            "max_ms": c.get("max_ms", default_max),
            "headers": {**default_headers, **c.get("headers", {})},
        })
    return checks


def parse_headers(header_list):
    out = {}
    for h in header_list or []:
        if ":" in h:
            k, v = h.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def main():
    ap = argparse.ArgumentParser(description="Dependency-free smoke / health-check runner.")
    ap.add_argument("--url", action="append", default=[], help="URL to check (repeatable)")
    ap.add_argument("--suite", help="path to a JSON suite file")
    ap.add_argument("--expect-status", type=int, default=200, help="expected status for --url checks")
    ap.add_argument("--expect-text", help="substring that must appear in the body")
    ap.add_argument("--expect-json-key", help="key that must exist in a JSON body")
    ap.add_argument("--max-ms", type=int, help="max latency budget in ms")
    ap.add_argument("--timeout", type=float, default=10, help="per-request timeout seconds")
    ap.add_argument("--insecure", action="store_true", help="skip TLS verification (internal/staging only)")
    ap.add_argument("--header", action="append", default=[], help="'Key: Value' header (repeatable)")
    ap.add_argument("--retries", type=int, default=0, help="retry a failing check N times (warm-up)")
    ap.add_argument("--retry-wait", type=float, default=2.0, help="seconds between retries")
    ap.add_argument("--json", action="store_true", help="emit JSON results")
    args = ap.parse_args()

    cli_headers = parse_headers(args.header)

    if args.suite:
        checks = load_suite(args.suite)
    elif args.url:
        checks, _ = build_checks_from_args(args)
    else:
        ap.error("provide --url (one or more) or --suite")

    if not checks:
        print("No checks to run.", file=sys.stderr)
        sys.exit(2)

    results = []
    for c in checks:
        headers = {**cli_headers, **c.get("headers", {})}
        attempt = 0
        while True:
            status, elapsed, body, err = do_request(
                c["url"], method=c.get("method", "GET"),
                headers=headers, timeout=args.timeout, insecure=args.insecure,
            )
            passed, reasons = evaluate(c, status, elapsed, body, err)
            if passed or attempt >= args.retries:
                break
            attempt += 1
            time.sleep(args.retry_wait)
        results.append({
            "name": c["name"], "url": c["url"], "status": status,
            "elapsed_ms": round(elapsed, 1), "passed": passed,
            "reasons": reasons, "attempts": attempt + 1,
        })

    passed_n = sum(1 for r in results if r["passed"])
    all_pass = passed_n == len(results)

    if args.json:
        print(json.dumps({"passed": all_pass, "passed_count": passed_n,
                          "total": len(results), "results": results}, indent=2))
    else:
        print(f"Smoke check: {passed_n}/{len(results)} passed\n")
        for r in results:
            flag = "PASS" if r["passed"] else "FAIL"
            st = r["status"] if r["status"] is not None else "ERR"
            retry = f" (after {r['attempts']} attempts)" if r["attempts"] > 1 else ""
            print(f"  [{flag}] {r['name']}  -> {st}  {r['elapsed_ms']:.0f}ms{retry}")
            for reason in r["reasons"]:
                print(f"         - {reason}")
        if not all_pass:
            print("\n>> Smoke test FAILED. Do not promote this build; investigate or roll back.")

    sys.exit(0 if all_pass else 1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
test_inventory.py — What's already tested, and (more usefully) what isn't.

Coverage tools tell you which *lines* ran during a test pass, but they need the suite to
actually run and the toolchain installed. This does something coarser but instantly useful with
zero setup: it lists your source modules, lists your test files, heuristically pairs them, and
flags **source modules that have no apparent test at all**. Those untested modules — especially
the high-risk ones (auth, payments, anything mutating data) — are where a QA plan should start.

It also counts tests by level (unit / integration / e2e / etc.) so you can see the shape of the
suite: a healthy pyramid has lots of unit and few E2E; an inverted one is a red flag.

Usage:
    python test_inventory.py <repo_root>
    python test_inventory.py <repo_root> --json
    python test_inventory.py <repo_root> --risk-only      # only show untested + risky modules

Heuristic, not a coverage report — a paired test file doesn't guarantee good coverage, and an
unpaired module might be tested indirectly. Use it to find gaps fast, then verify with a real
coverage run. Dependency-free (stdlib only).
"""
import argparse
import json
import os
import re
import sys

IGNORE_DIRS = {
    ".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next",
    ".nuxt", "out", "target", "vendor", ".pytest_cache", ".mypy_cache", "coverage",
    ".gradle", ".idea", ".tox", "migrations", "generated", "mocks", "__mocks__",
}

SRC_EXT = {".py", ".go", ".ts", ".tsx", ".js", ".jsx", ".java", ".kt", ".rb", ".rs", ".cs"}

# high-risk name signals — untested modules matching these get flagged loud
RISK_WORDS = [
    "auth", "login", "session", "token", "password", "crypto", "encrypt", "secret",
    "payment", "billing", "charge", "invoice", "checkout", "order", "wallet", "refund",
    "permission", "role", "access", "admin", "acl", "authoriz",
    "delete", "migrate", "schema", "transfer", "balance", "transaction",
    "upload", "download", "webhook", "callback", "api", "handler", "controller", "service",
]

TEST_NAME_RE = re.compile(
    r"(test_.*\.py$|.*_test\.py$|.*_test\.go$|.*\.test\.[jt]sx?$|.*\.spec\.[jt]sx?$|"
    r".*\.e2e\.[jt]sx?$|.*\.e2e-spec\.[jt]sx?$|"
    r".*Test\.java$|.*Tests\.java$|.*_spec\.rb$|.*_test\.rs$)"
)

LAYER_WORDS = {
    "e2e": ["e2e", "end-to-end", "playwright", "cypress", "selenium"],
    "integration": ["integration", "/it/", "integ", "inttest"],
    "load": ["load", "perf", "performance", "stress", "soak", "k6", "locust", "gatling", "jmeter", "benchmark"],
    "smoke": ["smoke", "healthcheck", "synthetic"],
    "security": ["security", "sast", "dast", "pentest", "vuln", "zap"],
    "api": ["contract", "postman", "newman", "api-test", "apitest"],
}


def walk(root):
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in IGNORE_DIRS and not d.startswith(".egg")]
        for f in fns:
            yield os.path.join(dp, f)


def is_test_file(relpath):
    norm = relpath.replace("\\", "/")
    return bool(TEST_NAME_RE.search(norm))


def layer_of(relpath):
    low = relpath.replace("\\", "/").lower()
    for layer, words in LAYER_WORDS.items():
        if any(w in low for w in words):
            return layer
    return "unit"


def stem_key(relpath):
    """Reduce a path to a comparable base name so tests and source can be paired."""
    base = os.path.basename(relpath)
    base = re.sub(r"\.(test|spec|e2e|e2e-spec)\.", ".", base)
    base = re.sub(r"^test_", "", base)
    base = re.sub(r"_test(\.\w+)$", r"\1", base)
    base = re.sub(r"_spec(\.\w+)$", r"\1", base)
    base = re.sub(r"(Test|Tests)\.java$", ".java", base)
    stem = os.path.splitext(base)[0].lower()
    return stem


def risk_score(relpath):
    low = relpath.lower()
    hits = [w for w in RISK_WORDS if w in low]
    return len(hits), hits


def inventory(root):
    root = os.path.abspath(root)
    src_files = []
    test_files = []

    for fp in walk(root):
        rel = os.path.relpath(fp, root)
        ext = os.path.splitext(fp)[1].lower()
        if ext not in SRC_EXT:
            continue
        if is_test_file(rel):
            test_files.append(rel)
        else:
            # skip obvious non-logic files
            base = os.path.basename(rel).lower()
            if base in ("__init__.py", "index.ts", "index.js", "main.tsx"):
                # keep index/main only if reasonably sized (they may hold logic)
                try:
                    if os.path.getsize(fp) < 400:
                        continue
                except OSError:
                    continue
            src_files.append(rel)

    # index test stems for pairing
    test_stems = {}
    by_layer = {}
    for t in test_files:
        layer = layer_of(t)
        by_layer.setdefault(layer, []).append(t)
        test_stems.setdefault(stem_key(t), []).append(t)

    tested, untested = [], []
    for s in src_files:
        key = stem_key(s)
        if key in test_stems:
            tested.append({"source": s, "tests": test_stems[key]})
        else:
            score, hits = risk_score(s)
            untested.append({"source": s, "risk": score, "risk_signals": hits})

    untested.sort(key=lambda x: (-x["risk"], x["source"]))
    layer_counts = {k: len(v) for k, v in sorted(by_layer.items())}

    total = len(src_files)
    paired = len(tested)
    pair_rate = round(100 * paired / total, 1) if total else 0.0

    risky_untested = [u for u in untested if u["risk"] > 0]

    # pyramid shape sanity
    unit = layer_counts.get("unit", 0)
    e2e = layer_counts.get("e2e", 0)
    shape = "unknown"
    if unit or e2e:
        if e2e > unit:
            shape = "INVERTED (more E2E than unit — expensive & flaky; rebalance toward unit)"
        elif unit >= max(3 * e2e, 1):
            shape = "healthy (unit-heavy)"
        else:
            shape = "top-heavy-ish (consider more unit tests)"

    return {
        "repo_root": root,
        "source_module_count": total,
        "test_file_count": len(test_files),
        "paired_modules": paired,
        "pairing_rate_percent": pair_rate,
        "tests_by_layer": layer_counts,
        "pyramid_shape": shape,
        "untested_module_count": len(untested),
        "risky_untested_count": len(risky_untested),
        "risky_untested": risky_untested[:40],
        "untested_sample": [u["source"] for u in untested[:40]],
        "paired_sample": tested[:20],
    }


def print_human(r, risk_only=False):
    print(f"Test inventory: {r['repo_root']}\n")
    print(f"Source modules      : {r['source_module_count']}")
    print(f"Test files          : {r['test_file_count']}")
    print(f"Modules with a test : {r['paired_modules']} ({r['pairing_rate_percent']}%)")
    print(f"Tests by layer      : {r['tests_by_layer'] or 'none'}")
    print(f"Pyramid shape       : {r['pyramid_shape']}\n")

    if r["risky_untested"]:
        print(f">> {r['risky_untested_count']} HIGH-RISK module(s) with no apparent test "
              f"(fix these first):")
        for u in r["risky_untested"]:
            print(f"     [risk {u['risk']}] {u['source']}   ({', '.join(u['risk_signals'])})")
        print()

    if not risk_only and r["untested_sample"]:
        rest = [s for s in r["untested_sample"]
                if s not in {u["source"] for u in r["risky_untested"]}]
        if rest:
            print("Other untested modules (sample):")
            for s in rest[:25]:
                print(f"     {s}")
            if r["untested_module_count"] > len(r["untested_sample"]):
                print(f"     ... and {r['untested_module_count'] - len(r['untested_sample'])} more")
    print("\nNote: pairing is a heuristic. Confirm real coverage with a coverage run before "
          "trusting the numbers — a paired file can still be poorly tested.")


def main():
    ap = argparse.ArgumentParser(description="Inventory tests and find untested modules.")
    ap.add_argument("repo_root")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--risk-only", action="store_true", help="show only untested high-risk modules")
    args = ap.parse_args()

    if not os.path.isdir(args.repo_root):
        print(f"Not a directory: {args.repo_root}", file=sys.stderr)
        sys.exit(1)

    r = inventory(args.repo_root)
    if args.json:
        print(json.dumps(r, indent=2))
    else:
        print_human(r, risk_only=args.risk_only)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
detect_test_stack.py — Figure out how a repo is built and tested before you write any tests.

The same testing goal has completely different implementations in a Go service vs a Next.js
app vs a FastAPI backend: which runner to use, where tests live, how coverage is measured, how
CI runs them. Guessing wrong wastes time and produces tests that don't fit the project. This
script inspects a repo and reports:

  - languages present (by manifest + source extensions)
  - test runners already configured (pytest, Jest, Vitest, Go testing, JUnit, Playwright, ...)
  - where existing tests live
  - coverage tooling
  - CI configuration
  - which LAYERS of testing appear to exist vs are missing (smoke/unit/api/integration/e2e/load/security)

The last part is the point: it tells you what to *build* vs what to *extend*.

Usage:
    python detect_test_stack.py <repo_root>
    python detect_test_stack.py <repo_root> --json

Dependency-free (stdlib only).
"""
import argparse
import json
import os
import re
import sys

IGNORE_DIRS = {
    ".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build",
    ".next", ".nuxt", "out", "target", "vendor", ".pytest_cache", ".mypy_cache",
    "coverage", ".gradle", ".idea", ".tox", "site-packages",
}

# extension -> language
LANG_BY_EXT = {
    ".py": "python", ".go": "go", ".ts": "typescript", ".tsx": "typescript",
    ".js": "javascript", ".jsx": "javascript", ".java": "java", ".kt": "kotlin",
    ".rb": "ruby", ".rs": "rust", ".cs": "csharp", ".cpp": "cpp", ".cc": "cpp",
    ".c": "c", ".php": "php", ".swift": "swift", ".scala": "scala",
}

# filename patterns that indicate a test file, and the layer they most likely belong to
TEST_FILE_PATTERNS = [
    (re.compile(r".*_test\.go$"), "unit"),                       # Go convention (level refined below)
    (re.compile(r"(^|.*/)test_.*\.py$"), "unit"),
    (re.compile(r".*_test\.py$"), "unit"),
    (re.compile(r".*\.test\.[jt]sx?$"), "unit"),
    (re.compile(r".*\.spec\.[jt]sx?$"), "unit"),
    (re.compile(r".*Test\.java$"), "unit"),
    (re.compile(r".*Tests\.java$"), "unit"),
    (re.compile(r".*_spec\.rb$"), "unit"),
    (re.compile(r".*\.e2e\.[jt]sx?$"), "e2e"),
    (re.compile(r".*\.e2e-spec\.[jt]sx?$"), "e2e"),
]

# words in a path that strongly imply a testing layer
LAYER_HINTS = {
    "e2e": ["e2e", "end-to-end", "end2end", "playwright", "cypress", "selenium", "webdriver"],
    "integration": ["integration", "/it/", "inttest", "integ"],
    "load": ["load", "perf", "performance", "stress", "soak", "benchmark", "k6", "locust", "gatling", "jmeter"],
    "smoke": ["smoke", "healthcheck", "health-check", "synthetic"],
    "security": ["security", "sast", "dast", "pentest", "zap", "vuln"],
    "api": ["api-test", "apitest", "contract", "postman", "newman"],
}


def walk_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS and not d.startswith(".egg")]
        for f in filenames:
            yield os.path.join(dirpath, f)


def read(path, limit=200000):
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            return fh.read(limit)
    except Exception:
        return ""


def detect(root):
    root = os.path.abspath(root)
    langs = {}
    manifests = set()
    test_files = []       # (relpath, layer)
    layer_paths = {k: [] for k in ("smoke", "unit", "api", "integration", "e2e", "load", "security")}
    ci_files = []
    all_rel = []

    package_json = {}
    pyproject_text = ""
    go_mod = False

    for fp in walk_files(root):
        rel = os.path.relpath(fp, root)
        all_rel.append(rel)
        base = os.path.basename(fp)
        ext = os.path.splitext(base)[1].lower()

        if ext in LANG_BY_EXT:
            langs[LANG_BY_EXT[ext]] = langs.get(LANG_BY_EXT[ext], 0) + 1

        # manifests
        if base in ("package.json", "pyproject.toml", "requirements.txt", "go.mod",
                    "pom.xml", "build.gradle", "build.gradle.kts", "Gemfile", "Cargo.toml",
                    "setup.py", "setup.cfg", "composer.json", "*.csproj"):
            manifests.add(base)
        if base == "package.json" and os.path.dirname(rel) in ("", "."):
            package_json = _safe_json(read(fp))
        if base == "pyproject.toml" and os.path.dirname(rel) in ("", "."):
            pyproject_text = read(fp)
        if base == "go.mod":
            go_mod = True

        # CI
        norm = rel.replace("\\", "/")
        if "/.github/workflows/" in "/" + norm and (ext in (".yml", ".yaml")):
            ci_files.append(rel)
        if base in (".gitlab-ci.yml", "Jenkinsfile", ".circleci", "azure-pipelines.yml",
                    "bitbucket-pipelines.yml", ".travis.yml"):
            ci_files.append(rel)

        # test files (by name)
        matched_layer = None
        for pat, layer in TEST_FILE_PATTERNS:
            if pat.match(norm):
                matched_layer = layer
                break
        # refine layer using path hints (a *_test.go under /integration/ is integration, etc.)
        low = norm.lower()
        for layer, words in LAYER_HINTS.items():
            if any(w in low for w in words):
                if matched_layer is None or matched_layer == "unit":
                    matched_layer = layer
                layer_paths[layer].append(rel)
        if matched_layer:
            test_files.append((rel, matched_layer))
            if matched_layer in layer_paths and rel not in layer_paths[matched_layer]:
                layer_paths[matched_layer].append(rel)

    runners = _detect_runners(package_json, pyproject_text, go_mod, all_rel, root)
    coverage = _detect_coverage(package_json, pyproject_text, all_rel)

    # which layers exist
    layers = {}
    for layer in ("smoke", "unit", "api", "integration", "e2e", "load", "security"):
        paths = sorted(set(layer_paths[layer]))
        layers[layer] = {"present": bool(paths), "examples": paths[:5], "count": len(paths)}
    # unit is also "present" if there are plain unit-pattern test files even without a layer folder
    unit_named = [r for (r, l) in test_files if l == "unit"]
    if unit_named:
        layers["unit"]["present"] = True
        layers["unit"]["count"] = max(layers["unit"]["count"], len(unit_named))
        if not layers["unit"]["examples"]:
            layers["unit"]["examples"] = sorted(unit_named)[:5]

    missing = [l for l, v in layers.items() if not v["present"]]

    primary_lang = max(langs, key=langs.get) if langs else None

    return {
        "repo_root": root,
        "languages": dict(sorted(langs.items(), key=lambda kv: -kv[1])),
        "primary_language": primary_lang,
        "manifests": sorted(manifests),
        "test_runners": runners,
        "coverage_tooling": coverage,
        "ci": {"present": bool(ci_files), "files": sorted(set(ci_files))[:10]},
        "test_file_count": len(test_files),
        "layers": layers,
        "missing_layers": missing,
        "recommendation": _recommend(primary_lang, runners, layers, missing),
    }


def _safe_json(text):
    try:
        return json.loads(text)
    except Exception:
        return {}


def _detect_runners(pkg, pyproject, go_mod, all_rel, root):
    found = []
    deps = {}
    if pkg:
        deps.update(pkg.get("dependencies", {}) or {})
        deps.update(pkg.get("devDependencies", {}) or {})
    depnames = set(deps.keys())

    def has(*names):
        return any(n in depnames for n in names)

    if has("jest", "ts-jest", "@types/jest"):
        found.append("jest")
    if has("vitest"):
        found.append("vitest")
    if has("mocha"):
        found.append("mocha")
    if has("@playwright/test", "playwright"):
        found.append("playwright")
    if has("cypress"):
        found.append("cypress")
    if has("@testing-library/react", "@testing-library/vue", "@testing-library/svelte"):
        found.append("testing-library")
    if has("supertest"):
        found.append("supertest")
    if has("k6"):
        found.append("k6")
    if has("newman"):
        found.append("newman(postman)")

    # python
    py_signal = pyproject + " " + " ".join(r for r in all_rel if r.endswith(("pytest.ini", "tox.ini", "setup.cfg", "conftest.py")))
    if "pytest" in py_signal or any(r.endswith("conftest.py") or r.endswith("pytest.ini") for r in all_rel):
        found.append("pytest")
    if "unittest" in pyproject:
        found.append("unittest")
    if "locust" in pyproject or any("locust" in r.lower() for r in all_rel):
        found.append("locust")

    # go
    if go_mod:
        found.append("go test")
        if any("testify" in read(os.path.join(root, "go.mod"), 100000) for _ in [0]):
            found.append("testify")

    # jvm
    if any(r.endswith("pom.xml") or r.endswith("build.gradle") or r.endswith("build.gradle.kts") for r in all_rel):
        found.append("junit(likely)")

    # ruby / rust
    if any(r.endswith("Gemfile") for r in all_rel):
        found.append("rspec/minitest(likely)")
    if any(r.endswith("Cargo.toml") for r in all_rel):
        found.append("cargo test")

    return sorted(set(found))


def _detect_coverage(pkg, pyproject, all_rel):
    tools = []
    deps = set()
    if pkg:
        deps |= set((pkg.get("dependencies") or {}).keys())
        deps |= set((pkg.get("devDependencies") or {}).keys())
    if "nyc" in deps or "c8" in deps:
        tools.append("c8/nyc")
    if "jest" in deps and (pkg.get("jest", {}) or {}).get("collectCoverage"):
        tools.append("jest --coverage")
    if "coverage" in pyproject or "pytest-cov" in pyproject or any("pytest-cov" in r for r in all_rel):
        tools.append("coverage.py / pytest-cov")
    if any(r.endswith(".coveragerc") for r in all_rel):
        tools.append("coverage.py")
    if any("codecov" in r.lower() or "coveralls" in r.lower() for r in all_rel):
        tools.append("codecov/coveralls upload")
    return sorted(set(tools)) or ["none detected"]


def _recommend(lang, runners, layers, missing):
    tips = []
    if not runners:
        tips.append("No test runner detected — Stage 3 must scaffold one for the primary language.")
    if "unit" in missing:
        tips.append("No unit tests found — start the pyramid base here (highest ROI).")
    if "smoke" in missing:
        tips.append("No smoke checks — add scripts/smoke_check.py against a base URL for a fast post-deploy gate.")
    if "e2e" in missing and lang in ("typescript", "javascript"):
        tips.append("No E2E — Playwright is the modern default for this stack.")
    if "load" in missing:
        tips.append("No load testing — scripts/load_test.py gives a dependency-free baseline; graduate to k6 if needed.")
    if "api" in missing:
        tips.append("No API/contract tests — if there's an OpenAPI/proto spec, generate contract tests from it.")
    if not tips:
        tips.append("Layers look reasonably covered — focus on gaps from test_inventory.py and flakiness.")
    return tips


def print_human(r):
    print(f"Test-stack scan: {r['repo_root']}\n")
    print(f"Primary language : {r['primary_language']}")
    print(f"Languages        : {', '.join(f'{k} ({v})' for k, v in r['languages'].items()) or 'none'}")
    print(f"Test runners     : {', '.join(r['test_runners']) or 'NONE DETECTED'}")
    print(f"Coverage tooling : {', '.join(r['coverage_tooling'])}")
    print(f"CI configured    : {'yes — ' + ', '.join(r['ci']['files']) if r['ci']['present'] else 'no'}")
    print(f"Test files found : {r['test_file_count']}\n")
    print("Testing layers:")
    for layer, v in r["layers"].items():
        flag = "PRESENT" if v["present"] else "MISSING"
        ex = f"  e.g. {v['examples'][0]}" if v["examples"] else ""
        print(f"  [{flag:7}] {layer:12} ({v['count']}){ex}")
    print("\nRecommendations:")
    for t in r["recommendation"]:
        print(f"  - {t}")


def main():
    ap = argparse.ArgumentParser(description="Detect the test stack of a repo.")
    ap.add_argument("repo_root")
    ap.add_argument("--json", action="store_true", help="emit JSON")
    args = ap.parse_args()

    if not os.path.isdir(args.repo_root):
        print(f"Not a directory: {args.repo_root}", file=sys.stderr)
        sys.exit(1)

    result = detect(args.repo_root)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print_human(result)


if __name__ == "__main__":
    main()

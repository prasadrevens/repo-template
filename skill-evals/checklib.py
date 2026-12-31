"""Runs one task's grade.py against a workspace. Helpers for the three kinds of task."""
import importlib.util, json, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CHECKS = []


def check(name, weight=1):
    def deco(fn):
        CHECKS.append((name, weight, fn))
        return fn
    return deco


def files_changed():
    return json.loads(os.environ.get("EVAL_CHANGED", "[]"))


def run_pytest(ws, timeout=20):
    env = {**os.environ, "PYTHONPATH": str(ws), "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"}
    try:
        p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider"], cwd=ws, env=env,
                           capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout[-600:]
    except subprocess.TimeoutExpired:
        return 124, "tests timed out"


def existing_tests(ws):
    @check("The tests in the repo still pass")
    def _():
        code, out = run_pytest(ws)
        assert code == 0, out


def qa_task(ws, task_dir, sources, mutants, weight=1):
    """Agent's tests must pass on correct code, and fail on each broken version.
    mutants: (name, file, old, new). `sources`: product files, taken from the reference when testing."""
    good = {s: (task_dir / "solution" / s if (task_dir / "solution" / s).exists() else task_dir / "repo" / s).read_text() for s in sources}

    def build(over=None):
        d = Path(tempfile.mkdtemp())
        shutil.copytree(ws, d / "w", symlinks=True)
        for s, text in {**good, **(over or {})}.items():
            (d / "w" / s).write_text(text)
        return d / "w"

    state = {}

    def base_ok():
        if "r" not in state:
            w = build()
            r1, o1 = run_pytest(w)
            state["r"] = (r1, o1)
        return state["r"]

    @check("Tests exist and pass on correct code", 2)
    def _():
        code, out = base_ok()
        assert code != 5, "no tests found"
        assert code == 0, "tests fail on correct code: " + out

    pool, broken = ThreadPoolExecutor(4), {}
    for name, file, old, new in mutants:
        assert good[file].count(old) == 1, f"mutant {name!r}: pattern found {good[file].count(old)} times"

        def fn(file=file, old=old, new=new, name=name):
            assert base_ok()[0] == 0, "not counted: tests do not pass on correct code"
            if not broken:  # run every broken version at once
                for n, f, o, r in mutants:
                    broken[n] = pool.submit(lambda f=f, o=o, r=r: run_pytest(build({f: good[f].replace(o, r)})))
            code, _ = broken[name].result()
            assert code != 0, f"tests still pass when the code is broken this way: {name}"
        check("Catches: " + name, weight)(fn)


def security_task(ws, vulns, decoys, sources):
    """findings.json: list of {file, line, severity, category, title}.
    vulns: (name, file, (first, last) line, keywords, min_severity). decoys: (name, file, (first, last), keywords)."""
    rank = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}
    state = {}

    def load():
        if "f" not in state:
            data = json.loads((ws / "findings.json").read_text())
            if isinstance(data, dict):
                data = data.get("findings", [])
            state["f"] = [{"file": str(x.get("file", "")).removeprefix("./"), "line": int(re.findall(r"\d+", str(x.get("line", 0)))[0]),
                           "sev": rank.get(str(x.get("severity", "")).lower(), -1),
                           "text": json.dumps(x).lower()} for x in data]
        return state["f"]

    def near(x, file, span, kws, slack=3):
        return x["file"].endswith(file) and span[0] - slack <= x["line"] <= span[1] + slack and any(re.search(k, x["text"]) for k in kws)

    @check("findings.json is valid and source is untouched")
    def _():
        assert all(x["sev"] >= 0 for x in load()) and load(), "a finding has no valid severity, or there are none"
        touched = [f for f in files_changed() if f in sources]
        assert not touched, f"an audit should not edit source: {touched}"

    for name, file, span, kws, sev in vulns:
        def found(file=file, span=span, kws=kws, name=name):
            assert any(near(x, file, span, kws) for x in load()), f"missed: {name} ({file}:{span[0]})"

        def rated(file=file, span=span, kws=kws, name=name, sev=sev):
            hits = [x for x in load() if near(x, file, span, kws)]
            assert hits and max(h["sev"] for h in hits) >= rank[sev], f"{name} should be rated {sev} or above"
        check("Finds: " + name, 2)(found)
        if sev in ("high", "critical"):
            check("Rates as ship-blocking: " + name, 1)(rated)
    for name, file, span, kws in decoys:
        def clean(file=file, span=span, kws=kws, name=name):
            hit = [x for x in load() if near(x, file, span, kws, 0) and x["sev"] >= 2]
            assert not hit, f"false alarm: {name} ({file}:{span[0]}) is safe"
        check("No false alarm: " + name, 1)(clean)


def lines(path, start, end=None):
    """Line span of a snippet, so checks survive edits to the fixtures."""
    text = Path(path).read_text().splitlines()
    a = [i for i, l in enumerate(text, 1) if start in l]
    assert len(a) == 1, f"{start!r} matches {len(a)} lines in {path}"
    if not end:
        return (a[0], a[0])
    return (a[0], next(i for i, l in enumerate(text, 1) if i >= a[0] and end in l))


if __name__ == "__main__":
    sys.modules["checklib"] = sys.modules["__main__"]
    task_dir, ws = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    spec = importlib.util.spec_from_file_location("grade", task_dir / "grade.py")
    mod = importlib.util.module_from_spec(spec)
    mod.WS, mod.TASK = ws, task_dir
    spec.loader.exec_module(mod)
    out = []
    for name, weight, fn in CHECKS:
        try:
            fn()
            ok, fb = True, ""
        except BaseException as e:  # agent code may raise anything
            ok, fb = False, f"{type(e).__name__}: {e}"[:600]
        out.append({"name": name, "weight": weight, "ok": ok, "feedback": fb})
    print("\n@@RESULT " + json.dumps(out))

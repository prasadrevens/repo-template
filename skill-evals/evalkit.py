#!/usr/bin/env python3
"""Shared scorer for the skill pilot. Python 3.10+; needs git and pytest.

  evalkit.py list
  evalkit.py prepare TASK --arm NAME [--skills DIR] [--trial N]   -> prints the workspace path
  evalkit.py run TASK ...same flags... [--model M] [--effort E]    -> prepare + claude -p + grade
  evalkit.py grade WORKSPACE                                       -> prints and saves the score
  evalkit.py score TASK (--skills DIR | --no-skill)                -> run once; last line is {"score","feedback","cost_usd"},
                                                                      exit 2 if the run itself failed
  evalkit.py report [--runs DIR]
  evalkit.py export --arm NAME [--arm NAME] [--out FILE]           -> one JSON line per run, for other threads
  evalkit.py selftest [TASK]                                         -> checks every task's scoring

TASK is an id, `skill/split`, or a skill name. Leave out --skills for the no-skill arm.
Final test tasks are not on the branch. See README.md.
"""
import argparse, collections, hashlib, json, os, re, shutil, statistics, subprocess, sys, tempfile, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import isolate

HERE = Path(__file__).resolve().parent
ROOTS = [HERE / "tasks"] + [Path(p) for p in os.environ.get("SKILL_EVAL_HELDOUT", "").split(os.pathsep) if p]
RUNS = Path(os.environ.get("SKILL_EVAL_RUNS", Path(tempfile.gettempdir()) / "skill-eval-runs"))
SPLITS = ("train", "val", "test")
PROCESS_DIRS = (".agent/", ".context/", ".qa/", ".claude/")  # skill bookkeeping, not product changes
JUNK = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules", ".venv", "venv"}
GIT = ["git", "-c", "user.name=eval", "-c", "user.email=eval@example.invalid", "-c", "commit.gpgsign=false"]


def all_tasks():
    out = {}
    for root in ROOTS:
        for p in sorted(root.glob("*/*/*/prompt.md")):
            d = p.parent
            out[d.name] = {"id": d.name, "skill": d.parent.parent.name, "split": d.parent.name, "dir": d}
    return out


def select(spec):
    ts = all_tasks()
    if spec in ts:
        return [ts[spec]]
    skill, _, split = spec.partition("/")
    got = [t for t in ts.values() if t["skill"] == skill and split in ("", t["split"])]
    if not got:
        sys.exit(f"no task matches {spec!r}; try: evalkit.py list")
    return got


def prepare(task, arm, skills, trial):
    base = RUNS.resolve() / arm / task["id"] / f"t{trial}"
    if base.exists():
        sys.exit(f"{base} exists; use another --trial or --arm")
    ws = base / "workspace"
    shutil.copytree(task["dir"] / "repo", ws, ignore=shutil.ignore_patterns("__pycache__"))
    (ws / ".gitignore").write_text("__pycache__/\n.pytest_cache/\n.claude/\n.agent/\n")
    prompt = (task["dir"] / "prompt.md").read_text().strip()
    if skills:
        shutil.copytree(skills, ws / ".claude" / "skills")
        s = task["skill"]
        if not (ws / ".claude/skills" / s / "SKILL.md").exists():
            sys.exit(f"{skills} has no {s}/SKILL.md")
        prompt = f"Use the {s} skill (.claude/skills/{s}/SKILL.md) for this task.\n\n{prompt}"
    subprocess.run([*GIT, "init", "-q"], cwd=ws, check=True)
    subprocess.run([*GIT, "add", "-A"], cwd=ws, check=True)
    subprocess.run([*GIT, "commit", "-qm", "start"], cwd=ws, check=True)
    (base / "prompt.txt").write_text(prompt + "\n")
    (base / "meta.json").write_text(json.dumps({"task": task["id"], "skill": task["skill"], "split": task["split"],
        "arm": arm, "trial": trial, "with_skill": bool(skills), "skills_sha256": tree_hash(skills) if skills else None}, indent=1))
    return base


def tree(root):
    """Relative path -> content hash. Links are recorded, never followed."""
    out = {}
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x not in JUNK]
        links = [x for x in dirs if (Path(d) / x).is_symlink()]
        for n in names + links:
            p = Path(d) / n
            rel = p.relative_to(root).as_posix()
            if p.is_symlink():
                out[rel] = "link:" + os.readlink(p)
            elif p.is_file() and not n.endswith(".pyc"):
                out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def tree_hash(root):
    return hashlib.sha256(json.dumps(sorted(tree(root).items())).encode()).hexdigest()


def changed(ws, task):
    """Product files added, edited or removed. Compares files directly: running git in a folder the agent
    controls could execute commands from its git config."""
    a, b = tree(task["dir"] / "repo"), tree(ws)
    b.pop(".gitignore", None)
    return sorted(f for f in a.keys() | b.keys() if a.get(f) != b.get(f) and not f.startswith(PROCESS_DIRS))


def grade(base):
    base = Path(base).resolve()
    base = base.parent if base.name == "workspace" else base
    meta = json.loads((base / "meta.json").read_text())
    task = all_tasks().get(meta["task"]) or sys.exit(f"unknown task {meta['task']}")
    ws = base / "workspace"
    files = changed(ws, task)
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp).resolve() / "ws"  # grade a copy, so scoring never alters the evidence
        shutil.copytree(ws, copy, symlinks=True, ignore=shutil.ignore_patterns(*JUNK, ".claude"))
        res = score_dir(task, copy, files, sandbox=True)  # it runs code the agent wrote
    res = {**meta, **res, "files_changed": files}
    (base / "score.json").write_text(json.dumps(res, indent=1))
    return res


def feedback(r):
    missed = [f"- {c['name']}: {c['feedback']}" for c in r["checks"] if not c["ok"]]
    return r.get("error") or ("Failed checks:\n" + "\n".join(missed) if missed else "All checks passed.")


_checked = set()


def score_dir(task, ws, files, sandbox=False):
    cmd = [sys.executable, str(HERE / "checklib.py"), str(task["dir"].resolve()), str(ws)]
    if sandbox:
        box = ws.parent
        (box / "tmp").mkdir()
        (box / "home").mkdir()
        env = isolate.env_for(box / "home", box / "tmp")
        conf = isolate.settings(box / "srt.json", [ws, box / "tmp", box / "home"], read=[HERE, task["dir"].resolve()])
        if "grade" not in _checked:
            isolate.verify(conf, env, ws, [], scoring=True)
            _checked.add("grade")
    else:
        env = dict(os.environ)
    env = {**env, "PYTHONPATH": os.pathsep.join([str(HERE), str(ws)]), "PYTHONDONTWRITEBYTECODE": "1",
           "EVAL_CHANGED": json.dumps(files)}
    try:
        p = (isolate.run(cmd, conf, env, ws, 600) if sandbox else
             subprocess.run(cmd, cwd=ws, env=env, capture_output=True, text=True, timeout=600))
        line = [l for l in p.stdout.splitlines() if l.startswith("@@RESULT ")]
        checks = json.loads(line[-1][9:]) if line else None
        err = "" if line else (p.stderr or p.stdout)[-800:]
    except subprocess.TimeoutExpired:
        checks, err = None, "scoring timed out"
    if checks is None:
        return {"score": 0.0, "checks": [], "error": err}
    total = sum(c["weight"] for c in checks)
    return {"score": round(sum(c["weight"] for c in checks if c["ok"]) / total, 4), "checks": checks}


class OverBudget(Exception):
    pass


def run(task, arm, skills, trial, model, effort, max_usd=None):
    token = next((t for t in isolate.TOKENS if os.environ.get(t)), None)
    if not token:
        raise isolate.NotIsolated("set CLAUDE_CODE_OAUTH_TOKEN (from `claude setup-token`) or ANTHROPIC_API_KEY. "
                                  "The locked run can't use your normal sign-in, because it can't see your home folder")
    base = prepare(task, arm, skills, trial)
    ws, meta = base / "workspace", json.loads((base / "meta.json").read_text())
    common = ["--model", model, "--output-format", "json", "--setting-sources", "project", "--strict-mcp-config",
              "--permission-mode", "acceptEdits", "--allowedTools", "Bash", "Skill", "Task", "Agent",
              "--disallowedTools", "WebFetch", "WebSearch"]
    (base / "home/.claude").mkdir(parents=True)
    (base / "tmp").mkdir()
    env = isolate.env_for(base / "home", base / "tmp", token)
    conf = isolate.settings(base / "srt.json", [ws, base / "home", base / "tmp"], claude=True, token=token)
    try:
        isolate.verify(conf, env, ws, [base, RUNS.resolve()], token)
    except isolate.NotIsolated:
        shutil.rmtree(base)  # nothing ran in it
        raise
    meta["claude_version"] = isolate.run(["claude", "--version"], conf, env, ws, 60).stdout.strip()
    if effort:
        common += ["--effort", effort]
    use, prompt, sid, nudges = collections.Counter(), (base / "prompt.txt").read_text(), None, 0
    while True:
        cmd = ["claude", "-p", *common] + (["--resume", sid] if sid else [])
        if max_usd:  # the limit covers the whole run, "continue" replies included
            cmd += ["--max-budget-usd", f"{max(max_usd - use['cost_usd'], 0.01):.4f}"]
        p = isolate.run(cmd, conf, env, ws, 3600, stdin=prompt)
        try:
            out = json.loads(p.stdout)
        except ValueError:
            out = {"is_error": True, "result": (p.stderr or p.stdout)[-500:]}
        if out.get("is_error"):  # an outage is not a score of zero
            spent = use["cost_usd"] + (out.get("total_cost_usd") or 0)
            (base / "error.json").write_text(json.dumps({**out, "run_cost_usd": spent}, indent=1))
            if out.get("subtype") == "error_max_budget_usd":
                raise OverBudget(json.dumps({"error": f"{task['id']} stopped at its ${max_usd} limit, not scored", "cost_usd": spent}))
            print(f"{task['id']}: run failed, not scored: {out.get('result')}", file=sys.stderr)
            return None
        sid = out["session_id"]
        for k, v in out.get("usage", {}).items():
            if isinstance(v, int):
                use[k] += v
        use["turns"] += out.get("num_turns", 0)
        use["ms"] += out.get("duration_ms", 0)
        use["cost_usd"] += out.get("total_cost_usd", 0)
        if changed(ws, task) or nudges == 3:
            break
        nudges += 1  # it stopped for approval before changing anything
        prompt = "Looks good, continue."
    (base / "answer.md").write_text(out.get("result") or "")
    meta.update(model=model, effort=effort or "default", nudges=nudges, usage=dict(use))
    (base / "meta.json").write_text(json.dumps(meta, indent=1))
    return grade(base)


def report(runs):
    rows = collections.defaultdict(list)
    for f in Path(runs).rglob("score.json"):
        r = json.loads(f.read_text())
        rows[(r["skill"], r["split"], r["arm"])].append(r)
    print("| Skill | Split | Arm | Runs | Mean score | Min-max | Perfect | Nudges | Mean output tokens |\n|---|---|---|---|---|---|---|---|---|")
    for (sk, sp, arm), rs in sorted(rows.items(), key=lambda x: (x[0][0], SPLITS.index(x[0][1]), x[0][2])):
        s = [r["score"] for r in rs]
        tok = [r["usage"]["output_tokens"] for r in rs if r.get("usage", {}).get("output_tokens")]
        print(f"| {sk} | {sp} | {arm} | {len(s)} | {statistics.mean(s):.3f} | {min(s):.2f}-{max(s):.2f} | "
              f"{sum(x == 1 for x in s)}/{len(s)} | {sum(r.get('nudges', 0) for r in rs)} | {round(statistics.mean(tok)) if tok else 'n/a'} |")


def export(runs, arms, out):
    """Scores other threads may reuse. Final test rows carry the score only, so they can't be learned from."""
    rows = []
    for f in sorted(Path(runs).rglob("score.json")):
        r = json.loads(f.read_text())
        if r["arm"] in arms and not r.get("error"):
            row = {k: r.get(k) for k in ("skill", "split", "task", "arm", "trial", "score", "model", "effort", "nudges",
                                         "claude_version", "skills_sha256", "usage")}
            if r["split"] != "test":
                row["feedback"] = feedback(r)
            rows.append(row)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text("".join(json.dumps(r) + "\n" for r in rows))
    print(f"{len(rows)} runs written to {out}")


def selftest(spec=None):
    """The untouched repo must score low and the reference answer must score 1.0."""
    def one(t):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a", Path(tmp) / "b"
            shutil.copytree(t["dir"] / "repo", a)
            shutil.copytree(t["dir"] / "repo", b)
            shutil.copytree(t["dir"] / "solution", b, dirs_exist_ok=True)
            files = [str(p.relative_to(t["dir"] / "solution")) for p in (t["dir"] / "solution").rglob("*") if p.is_file()]
            return t, score_dir(t, a, []), score_dir(t, b, files)

    bad = 0
    with ThreadPoolExecutor(4) as pool:
        for t, lo, hi in pool.map(one, select(spec) if spec else all_tasks().values()):
            ok = lo["score"] <= 0.5 and hi["score"] == 1
            bad += not ok
            print(f"{'ok ' if ok else 'BAD'} {t['skill']}/{t['split']}/{t['id']}: untouched {lo['score']:.2f}, reference {hi['score']:.2f}")
            for c in hi["checks"]:
                if not c["ok"]:
                    print("     reference fails:", c["name"], "-", c["feedback"])
            if hi.get("error"):
                print("    ", hi["error"])
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    sub.add_parser("selftest").add_argument("task", nargs="?")
    for n in ("prepare", "run"):
        p = sub.add_parser(n)
        p.add_argument("task")
        p.add_argument("--arm", required=True)
        p.add_argument("--skills")
        p.add_argument("--trial", type=int, default=1)
        if n == "run":
            p.add_argument("--model", default="claude-opus-5-6")
            p.add_argument("--effort")
            p.add_argument("--max-usd", type=float, help="stop a single run at this cost")
    p = sub.add_parser("score")
    p.add_argument("task")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--skills")
    g.add_argument("--no-skill", action="store_true")
    p.add_argument("--model", default="claude-opus-5-6")
    p.add_argument("--effort")
    p.add_argument("--max-usd", type=float)
    sub.add_parser("grade").add_argument("workspace")
    sub.add_parser("report").add_argument("--runs", default=RUNS)
    p = sub.add_parser("export")
    p.add_argument("--runs", default=RUNS)
    p.add_argument("--arm", action="append", required=True)
    p.add_argument("--out", default=HERE / "results" / "baseline.jsonl")
    a = ap.parse_args()
    if a.cmd == "list":
        for t in all_tasks().values():
            print(f"{t['skill']}/{t['split']}/{t['id']}")
    elif a.cmd == "selftest":
        sys.exit(1 if selftest(a.task) else 0)
    elif a.cmd == "export":
        export(a.runs, a.arm, a.out)
    elif a.cmd == "report":
        report(a.runs)
    elif a.cmd == "grade":
        r = grade(a.workspace)
        print(json.dumps(r, indent=1))
        print(json.dumps({"score": r["score"], "feedback": feedback(r)}))
        sys.exit(2 if r.get("error") else 0)
    elif a.cmd == "score":
        t = select(a.task)
        if len(t) != 1:
            sys.exit("score takes one task id")
        r = run(t[0], f"score-{uuid.uuid4().hex[:10]}", a.skills, 1, a.model, a.effort, a.max_usd)
        if r is None or r.get("error"):
            sys.exit(2)
        print(json.dumps({"score": r["score"], "feedback": feedback(r), "cost_usd": r["usage"].get("cost_usd", 0)}))
    else:
        for t in select(a.task):
            if a.cmd == "prepare":
                print(prepare(t, a.arm, a.skills, a.trial))
            else:
                r = run(t, a.arm, a.skills, a.trial, a.model, a.effort, a.max_usd)
                if r:
                    print(f"{t['id']}: {r['score']:.2f}", *[f"\n  missed {c['name']}: {c['feedback']}" for c in r["checks"] if not c["ok"]])


if __name__ == "__main__":
    try:
        main()
    except isolate.NotIsolated as e:
        print(f"Refusing to start: {e}", file=sys.stderr)
        sys.exit(3)
    except OverBudget as e:
        print(e)
        sys.exit(4)

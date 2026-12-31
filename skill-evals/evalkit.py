#!/usr/bin/env python3
"""Shared scorer for the skill pilot. Python 3.10+; needs git and pytest.

  evalkit.py list
  evalkit.py prepare TASK --arm NAME [--skills DIR] [--trial N]   -> prints the workspace path
  evalkit.py run TASK ...same flags... [--model M] [--effort E]    -> prepare + claude -p + grade
  evalkit.py grade WORKSPACE                                       -> prints and saves the score
  evalkit.py score TASK (--skills DIR | --no-skill)                -> run once; last line is {"score","feedback","cost_usd"},
                                                                      exit 2 if the run itself failed
  evalkit.py report [--runs DIR]
  evalkit.py selftest [TASK]                                         -> checks every task's scoring

TASK is an id, `skill/split`, or a skill name. Leave out --skills for the no-skill arm.
Final test tasks are not on the branch. See README.md.
"""
import argparse, collections, json, os, re, shutil, statistics, subprocess, sys, tempfile, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOTS = [HERE / "tasks"] + [Path(p) for p in os.environ.get("SKILL_EVAL_HELDOUT", "").split(os.pathsep) if p]
RUNS = Path(os.environ.get("SKILL_EVAL_RUNS", Path(tempfile.gettempdir()) / "skill-eval-runs"))
SPLITS = ("train", "val", "test")
PROCESS_DIRS = (".agent/", ".context/", ".qa/", ".claude/")  # skill bookkeeping, not product changes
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
    base = RUNS / arm / task["id"] / f"t{trial}"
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
    base_sha = subprocess.run([*GIT, "rev-parse", "HEAD"], cwd=ws, capture_output=True, text=True).stdout.strip()
    (base / "prompt.txt").write_text(prompt + "\n")
    (base / "meta.json").write_text(json.dumps({"task": task["id"], "skill": task["skill"], "split": task["split"],
        "arm": arm, "trial": trial, "base": base_sha, "with_skill": bool(skills)}, indent=1))
    return base


def changed(ws, base_sha):
    """Product files changed since the start, whether or not the agent committed."""
    a = subprocess.run([*GIT, "diff", "--name-only", base_sha], cwd=ws, capture_output=True, text=True).stdout.split("\n")
    b = subprocess.run([*GIT, "ls-files", "-o", "--exclude-standard"], cwd=ws, capture_output=True, text=True).stdout.split("\n")
    return sorted({f for f in a + b if f and not f.startswith(PROCESS_DIRS)})


def grade(base):
    base = Path(base).resolve()
    base = base.parent if base.name == "workspace" else base
    meta = json.loads((base / "meta.json").read_text())
    task = all_tasks().get(meta["task"]) or sys.exit(f"unknown task {meta['task']}")
    ws = base / "workspace"
    files = changed(ws, meta["base"])
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "ws"  # grade a copy, so scoring never alters the evidence
        shutil.copytree(ws, copy, ignore=shutil.ignore_patterns(".git", ".claude", "__pycache__", ".pytest_cache"))
        res = score_dir(task, copy, files)
    res = {**meta, **res, "files_changed": files}
    (base / "score.json").write_text(json.dumps(res, indent=1))
    return res


def feedback(r):
    missed = [f"- {c['name']}: {c['feedback']}" for c in r["checks"] if not c["ok"]]
    return r.get("error") or ("Failed checks:\n" + "\n".join(missed) if missed else "All checks passed.")


def score_dir(task, ws, files):
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(HERE), str(ws)]), "PYTHONDONTWRITEBYTECODE": "1",
           "EVAL_CHANGED": json.dumps(files)}
    try:
        p = subprocess.run([sys.executable, str(HERE / "checklib.py"), str(task["dir"]), str(ws)], cwd=ws, env=env,
                           capture_output=True, text=True, timeout=600)
        line = [l for l in p.stdout.splitlines() if l.startswith("@@RESULT ")]
        checks = json.loads(line[-1][9:]) if line else None
        err = "" if line else (p.stderr or p.stdout)[-800:]
    except subprocess.TimeoutExpired:
        checks, err = None, "scoring timed out"
    if checks is None:
        return {"score": 0.0, "checks": [], "error": err}
    total = sum(c["weight"] for c in checks)
    return {"score": round(sum(c["weight"] for c in checks if c["ok"]) / total, 4), "checks": checks}


def run(task, arm, skills, trial, model, effort):
    base = prepare(task, arm, skills, trial)
    ws, meta = base / "workspace", json.loads((base / "meta.json").read_text())
    common = ["--model", model, "--output-format", "json", "--setting-sources", "project", "--strict-mcp-config",
              "--permission-mode", "acceptEdits", "--allowedTools", "Bash", "Skill", "Task", "Agent"]
    if effort:
        common += ["--effort", effort]
    use, prompt, sid, nudges = collections.Counter(), (base / "prompt.txt").read_text(), None, 0
    while True:
        cmd = ["claude", "-p", prompt, *common] + (["--resume", sid] if sid else [])
        p = subprocess.run(cmd, cwd=ws, capture_output=True, text=True, timeout=3600, stdin=subprocess.DEVNULL)
        try:
            out = json.loads(p.stdout)
        except ValueError:
            out = {"is_error": True, "result": (p.stderr or p.stdout)[-500:]}
        if out.get("is_error"):  # an outage is not a score of zero
            (base / "error.json").write_text(json.dumps(out, indent=1))
            print(f"{task['id']}: run failed, not scored: {out.get('result')}", file=sys.stderr)
            return None
        sid = out["session_id"]
        for k, v in out.get("usage", {}).items():
            if isinstance(v, int):
                use[k] += v
        use["turns"] += out.get("num_turns", 0)
        use["ms"] += out.get("duration_ms", 0)
        use["cost_usd"] += out.get("total_cost_usd", 0)
        if changed(ws, meta["base"]) or nudges == 3:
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
    p = sub.add_parser("score")
    p.add_argument("task")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--skills")
    g.add_argument("--no-skill", action="store_true")
    p.add_argument("--model", default="claude-opus-5-6")
    p.add_argument("--effort")
    sub.add_parser("grade").add_argument("workspace")
    sub.add_parser("report").add_argument("--runs", default=RUNS)
    a = ap.parse_args()
    if a.cmd == "list":
        for t in all_tasks().values():
            print(f"{t['skill']}/{t['split']}/{t['id']}")
    elif a.cmd == "selftest":
        sys.exit(1 if selftest(a.task) else 0)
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
        r = run(t[0], f"score-{uuid.uuid4().hex[:10]}", a.skills, 1, a.model, a.effort)
        if r is None or r.get("error"):
            sys.exit(2)
        print(json.dumps({"score": r["score"], "feedback": feedback(r), "cost_usd": r["usage"].get("cost_usd", 0)}))
    else:
        for t in select(a.task):
            if a.cmd == "prepare":
                print(prepare(t, a.arm, a.skills, a.trial))
            else:
                r = run(t, a.arm, a.skills, a.trial, a.model, a.effort)
                if r:
                    print(f"{t['id']}: {r['score']:.2f}", *[f"\n  missed {c['name']}: {c['feedback']}" for c in r["checks"] if not c["ok"]])


if __name__ == "__main__":
    main()

"""Optimize the body of one SKILL.md with GEPA, then score it on held-out tasks.

Two separate commands, so optimization can never read the final test tasks:

  optimize  evolves the skill on `train` tasks, selects on `val` tasks, then re-runs
            seed and winner on `val`. The seed is kept unless the win repeats.
  test      scores no-skill, seed, placebo (the seed again) and winner on `test` tasks.

Tasks and scoring come from skill-evals/evalkit.py (`list` and `score`). A run that fails is
retried once and then aborts everything: it is never recorded as a score. Final test tasks are
only visible to `test`, and only when SKILL_EVAL_HELDOUT points at them.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

EVALKIT = Path(__file__).resolve().parents[2] / "skill-evals" / "evalkit.py"
FRONTMATTER = re.compile(r"\A---\n.*?\n---\n", re.S)


class BudgetExceeded(RuntimeError):
    pass


class Budget:
    """Dollar cap over scorer and reflection calls. Calls in flight can overshoot it."""

    def __init__(self, cap: float):
        self.cap, self.spent, self.calls = cap, 0.0, 0
        self._lock = threading.Lock()

    def check(self) -> None:
        if self.spent >= self.cap:
            raise BudgetExceeded(f"spent ${self.spent:.2f} of ${self.cap:.2f}")

    def add(self, usd: float) -> None:
        with self._lock:
            self.spent += usd
            self.calls += 1

    def __call__(self, _state) -> bool:  # GEPA stopper: checked between iterations
        return self.spent >= self.cap


def split_skill(text: str) -> tuple[str, str]:
    """Frontmatter stays fixed: rewriting it changes when a skill triggers, not how well it works."""
    m = FRONTMATTER.match(text)
    if not m:
        raise ValueError("SKILL.md has no YAML frontmatter")
    return m.group(0), text[m.end():]


def eval_env(heldout: bool) -> dict:
    env = dict(os.environ)
    if not heldout:
        env.pop("SKILL_EVAL_HELDOUT", None)  # optimization must not be able to see final test tasks
    return env


def load_tasks(evalkit: Path, skill: str, splits: tuple[str, ...], heldout: bool) -> dict[str, list[str]]:
    p = subprocess.run([sys.executable, str(evalkit), "list"], capture_output=True, text=True, check=True,
                       env=eval_env(heldout))
    rows = [line.split("/") for line in p.stdout.split()]
    out = {s: [t for sk, sp, t in rows if sk == skill and sp == s] for s in splits}
    for s, ts in out.items():
        if not ts:
            raise ValueError(f"no {s} tasks for {skill}" + (" (set SKILL_EVAL_HELDOUT)" if s == "test" else ""))
    return out


class Scorer:
    def __init__(self, a, budget: Budget, heldout: bool):
        self.evalkit, self.skill_dir, self.budget = a.evalkit, a.skill, budget
        self.log, self.timeout, self.env = a.out / "calls.jsonl", a.timeout, eval_env(heldout)
        self.extra = ["--model", a.model] + (["--effort", a.effort] if a.effort else [])
        self.frontmatter, self.seed_body = split_skill((a.skill / "SKILL.md").read_text())
        self._lock = threading.Lock()

    def __call__(self, body: str | None, task: str, phase: str) -> tuple[float, dict]:
        with tempfile.TemporaryDirectory() as tmp:
            cmd = [sys.executable, str(self.evalkit), "score", task, *self.extra]
            if body is None:
                cmd.append("--no-skill")
            else:
                pack = Path(tmp) / "skills"  # the whole pack, so _shared/ and sibling skills resolve
                shutil.copytree(self.skill_dir.parent, pack)
                (pack / self.skill_dir.name / "SKILL.md").write_text(self.frontmatter + body)
                cmd += ["--skills", str(pack)]
            for _ in range(2):
                self.budget.check()
                left = f"{self.budget.cap - self.budget.spent:.2f}"  # no single run may outspend what is left
                p = subprocess.run([*cmd, "--max-usd", max(left, "0.01", key=float)], capture_output=True, text=True,
                                   timeout=self.timeout, env=self.env)
                if p.returncode == 0:
                    break
                if p.returncode == 4:  # stopped at the cost limit: its cost counts, but it has no score
                    self.budget.add(float(json.loads(p.stdout.strip().splitlines()[-1])["cost_usd"]))
                    raise BudgetExceeded(f"{task} was stopped at the ${left} still available")
                if p.returncode == 3:  # evalkit's sandbox is not tight: never retry past it
                    raise RuntimeError(f"evalkit refused to run unlocked: {p.stderr[-2000:]}")
            else:
                raise RuntimeError(f"scorer failed twice on {task}: {p.stderr[-2000:]}")
        out = json.loads(p.stdout.strip().splitlines()[-1])
        score = float(out["score"])
        if not 0 <= score <= 1:
            raise ValueError(f"score {score} for {task} is outside 0..1")
        self.budget.add(float(out["cost_usd"]))
        with self._lock, self.log.open("a") as f:
            f.write(json.dumps({"phase": phase, "task": task, "score": score,
                                "cost_usd": out["cost_usd"], "chars": len(body or "")}) + "\n")
        return score, {"task": task, "feedback": out["feedback"]}

    def mean(self, body: str | None, tasks: list[str], repeats: int, phase: str, workers: int) -> dict:
        jobs = [t for t in tasks for _ in range(repeats)]
        with ThreadPoolExecutor(workers) as ex:
            scores = [s for s, _ in ex.map(lambda t: self(body, t, phase), jobs)]
        per_task = {t: statistics.mean(scores[i * repeats:(i + 1) * repeats]) for i, t in enumerate(tasks)}
        return {"mean": statistics.mean(per_task.values()), "per_task": per_task}


def claude_reflection(model: str, budget: Budget, timeout: int):
    """GEPA's documented `claude -p` proposer, with tools off so it only sees GEPA's prompt."""

    def lm(prompt) -> str:
        budget.check()
        if not isinstance(prompt, str):
            prompt = "\n\n".join(f"[{m['role']}]\n{m['content']}" for m in prompt)
        with tempfile.TemporaryDirectory() as cwd:
            p = subprocess.run(
                ["claude", "-p", "--model", model, "--effort", "medium", "--tools", "",
                 "--setting-sources", "", "--strict-mcp-config", "--no-session-persistence",
                 "--output-format", "json"],
                input=prompt, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        try:
            out = json.loads(p.stdout)
        except json.JSONDecodeError:
            raise RuntimeError(f"claude -p failed: {(p.stderr or p.stdout)[-2000:]}") from None
        if out.get("is_error"):
            raise RuntimeError(f"claude -p failed: {out.get('result')}")
        budget.add(float(out["total_cost_usd"]))
        return out["result"]

    return lm


def run_optimize(a, reflection_lm=None) -> dict:
    from gepa.optimize_anything import EngineConfig, GEPAConfig, ReflectionConfig, optimize_anything

    a.out.mkdir(parents=True, exist_ok=False)
    tasks = load_tasks(a.evalkit, a.skill.name, ("train", "val"), heldout=False)
    budget = Budget(a.max_usd)
    scorer = Scorer(a, budget, heldout=False)
    seed = scorer.seed_body
    max_chars = int(len(seed) * a.max_growth)

    def evaluator(candidate: str, example: str):
        if len(candidate) > max_chars:  # rejected without spending a model call
            return 0.0, {"feedback": f"Rejected: {len(candidate)} characters, limit {max_chars}. Delete or merge rules."}
        return scorer(candidate, example, "optimize")

    result = optimize_anything(
        seed_candidate=seed, evaluator=evaluator, dataset=tasks["train"], valset=tasks["val"],
        objective="Improve this agent skill so that a strong coding model scores higher on unseen tasks of the same kind.",
        background=(
            "The text is the body of a SKILL.md file. Its frontmatter is fixed. Keep links to files under "
            "knowledge/, references/ and templates/ valid. Write general guidance, never facts about a "
            f"specific task. Prefer deleting or merging rules to adding them. Hard limit: {max_chars} characters."),
        config=GEPAConfig(
            engine=EngineConfig(run_dir=str(a.out / "gepa"), seed=a.seed, max_metric_calls=a.max_evals,
                                max_workers=a.workers),
            reflection=ReflectionConfig(
                reflection_lm=reflection_lm or claude_reflection(a.reflection_model, budget, a.timeout),
                reflection_minibatch_size=a.minibatch),
            stop_callbacks=budget),
    )
    best = result.best_candidate
    summary = {
        "skill": a.skill.name, "gepa_val_seed": result.val_aggregate_scores[0],
        "gepa_val_best": result.val_aggregate_scores[result.best_idx],
        "candidates": len(result.candidates), "accepted": False, "reason": "GEPA returned the seed",
    }
    if best != seed:
        s = scorer.mean(seed, tasks["val"], a.confirm_repeats, "confirm-seed", a.workers)["mean"]
        b = scorer.mean(best, tasks["val"], a.confirm_repeats, "confirm-best", a.workers)["mean"]
        summary |= {"confirm_val_seed": s, "confirm_val_best": b, "accepted": b > s,
                    "reason": "validation win repeated" if b > s else "validation win did not repeat"}
        (a.out / "SKILL.best.md").write_text(scorer.frontmatter + best)
    chosen = best if summary["accepted"] else seed
    (a.out / "SKILL.chosen.md").write_text(scorer.frontmatter + chosen)
    summary |= {"seed_chars": len(seed), "chosen_chars": len(chosen), "calls": budget.calls,
                "spent_usd": round(budget.spent, 4)}
    (a.out / "optimize.json").write_text(json.dumps(summary, indent=2))
    return summary


def reuse_baseline(a, tasks: list[str]) -> dict:
    """Shared baseline arms, taken only when model, effort, Claude version, skills and trials all match."""
    if not a.baseline:
        return {}
    spec = importlib.util.spec_from_file_location("evalkit", a.evalkit)
    kit = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(a.evalkit.parent))
    spec.loader.exec_module(kit)
    version = subprocess.run(["claude", "--version"], capture_output=True, text=True, check=True).stdout.strip()
    pack_hash = kit.tree_hash(a.skill.parent)
    rows = [json.loads(line) for line in a.baseline.read_text().splitlines() if line.strip()]
    found = {}
    for name, arm, sha in (("no_skill", "no-skill", None), ("current", "current", pack_hash),
                           ("placebo", "placebo", pack_hash)):
        per_task = {}
        for t in tasks:
            got = {r["trial"]: r["score"] for r in rows
                   if r["task"] == t and r["arm"] == arm and r["split"] == "test" and r["model"] == a.model
                   and r["effort"] == (a.effort or "default") and r["claude_version"] == version
                   and r["skills_sha256"] == sha}
            if len(got) == a.repeats:
                per_task[t] = statistics.mean(got.values())
        if len(per_task) == len(tasks):
            found[name] = {"mean": statistics.mean(per_task.values()), "per_task": per_task, "reused": True}
    return found


def run_test(a) -> dict:
    tasks = load_tasks(a.evalkit, a.skill.name, ("test",), heldout=True)["test"]
    budget = Budget(a.max_usd)
    scorer = Scorer(a, budget, heldout=True)
    _, chosen = split_skill((a.out / "SKILL.chosen.md").read_text())
    arms = {"no_skill": None, "current": scorer.seed_body, "placebo": scorer.seed_body, "gepa": chosen}
    res = reuse_baseline(a, tasks)
    for k, v in arms.items():
        if k not in res and (k != "gepa" or chosen != scorer.seed_body):
            res[k] = scorer.mean(v, tasks, a.repeats, f"test-{k}", a.workers)
    # An unchanged skill is the current skill: a second noisy run of it is not a GEPA result.
    res.setdefault("gepa", res["current"])
    summary = {"skill": a.skill.name, "tasks": len(tasks), "repeats": a.repeats,
               "gepa_changed_skill": chosen != scorer.seed_body, "arms": res,
               "spent_usd": round(budget.spent, 4)}
    (a.out / "test.json").write_text(json.dumps(summary, indent=2))
    return summary


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("optimize", "test"):
        s = sub.add_parser(name)
        s.add_argument("--skill", type=Path, required=True, help="skill directory inside the skill pack")
        s.add_argument("--evalkit", type=Path, default=EVALKIT)
        s.add_argument("--model", default="claude-opus-5-6")
        s.add_argument("--effort", default=None)
        s.add_argument("--out", type=Path, required=True)
        s.add_argument("--max-usd", type=float, required=True, help="hard stop for this command")
        s.add_argument("--workers", type=int, default=4)
        s.add_argument("--timeout", type=int, default=14400)
        if name == "test":
            s.add_argument("--repeats", type=int, default=3)
            s.add_argument("--baseline", type=Path, help="skill-evals/results/baseline.jsonl, to reuse matching scores")
        else:
            s.add_argument("--max-evals", type=int, default=22)
            s.add_argument("--minibatch", type=int, default=2)
            s.add_argument("--confirm-repeats", type=int, default=2)
            s.add_argument("--max-growth", type=float, default=1.1)
            s.add_argument("--reflection-model", default="claude-opus-5-6")
            s.add_argument("--seed", type=int, default=0)
    return p


if __name__ == "__main__":
    args = parser().parse_args()
    args.skill, args.evalkit = args.skill.resolve(), args.evalkit.resolve()
    print(json.dumps((run_optimize if args.cmd == "optimize" else run_test)(args), indent=2))

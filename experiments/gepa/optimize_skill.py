"""Optimize the body of one SKILL.md with GEPA, then score it on held-out tasks.

Two separate commands, so optimization can never read the final test tasks:

  optimize  evolves the skill on `train` tasks, selects on `val` tasks, then re-runs
            seed and winner on `val`. The seed is kept unless the win repeats.
  test      scores no-skill, seed and winner on `test` tasks.

Tasks:  JSONL, one object per line, with at least "id" and "split" (train|val|test).
Scorer: any command. It is called as
            <scorer> --task-file task.json --skill-dir DIR     (or --no-skill)
        and must print one JSON object as its last stdout line:
            {"score": 0..1, "feedback": "why", "cost_usd": 0.12}
        A crash or malformed output aborts the run: it is never recorded as a score.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import shutil
import statistics
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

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


def load_tasks(path: Path, splits: tuple[str, ...]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {s: [] for s in splits}
    seen: set[str] = set()
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        t = json.loads(line)
        if t["split"] not in ("train", "val", "test"):
            raise ValueError(f"task {t['id']}: unknown split {t['split']!r}")
        if t["id"] in seen:
            raise ValueError(f"duplicate task id {t['id']}")
        seen.add(t["id"])
        if t["split"] in out:
            out[t["split"]].append(t)
    for s, ts in out.items():
        if not ts:
            raise ValueError(f"no {s} tasks in {path}")
    return out


class Scorer:
    def __init__(self, command: str, skill_dir: Path, budget: Budget, log: Path, timeout: int):
        self.command, self.skill_dir = shlex.split(command), skill_dir
        self.budget, self.log, self.timeout = budget, log, timeout
        self.frontmatter, self.seed_body = split_skill((skill_dir / "SKILL.md").read_text())
        self._lock = threading.Lock()

    def __call__(self, body: str | None, task: dict, phase: str) -> tuple[float, dict]:
        self.budget.check()
        with tempfile.TemporaryDirectory() as tmp:
            task_file = Path(tmp) / "task.json"
            task_file.write_text(json.dumps(task))
            cmd = [*self.command, "--task-file", str(task_file)]
            if body is None:
                cmd.append("--no-skill")
            else:
                # Copy the whole skill so links to knowledge/ and references/ still resolve.
                # Keep its siblings (_shared/ etc.) too, because the skills refer to them.
                pack = Path(tmp) / "skills"
                shutil.copytree(self.skill_dir.parent, pack)
                skill = pack / self.skill_dir.name
                (skill / "SKILL.md").write_text(self.frontmatter + body)
                cmd += ["--skill-dir", str(skill)]
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout)
        if p.returncode != 0:
            raise RuntimeError(f"scorer failed on {task['id']}: {p.stderr[-2000:]}")
        out = json.loads(p.stdout.strip().splitlines()[-1])
        score = float(out["score"])
        if not 0 <= score <= 1:
            raise ValueError(f"score {score} for {task['id']} is outside 0..1")
        self.budget.add(float(out["cost_usd"]))
        with self._lock, self.log.open("a") as f:
            f.write(json.dumps({"phase": phase, "task": task["id"], "score": score,
                                "cost_usd": out["cost_usd"], "chars": len(body or "")}) + "\n")
        return score, {"task": task.get("prompt", task["id"]), "feedback": out.get("feedback", "")}

    def mean(self, body: str | None, tasks: list[dict], repeats: int, phase: str, workers: int) -> dict:
        jobs = [t for t in tasks for _ in range(repeats)]
        with ThreadPoolExecutor(workers) as ex:
            scores = [s for s, _ in ex.map(lambda t: self(body, t, phase), jobs)]
        per_task = {t["id"]: statistics.mean(scores[i * repeats:(i + 1) * repeats]) for i, t in enumerate(tasks)}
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
    tasks = load_tasks(a.tasks, ("train", "val"))
    budget = Budget(a.max_usd)
    scorer = Scorer(a.scorer, a.skill, budget, a.out / "calls.jsonl", a.timeout)
    seed = scorer.seed_body
    max_chars = int(len(seed) * a.max_growth)

    def evaluator(candidate: str, example: dict):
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


def run_test(a) -> dict:
    tasks = load_tasks(a.tasks, ("test",))["test"]
    budget = Budget(a.max_usd)
    scorer = Scorer(a.scorer, a.skill, budget, a.out / "calls.jsonl", a.timeout)
    _, chosen = split_skill((a.out / "SKILL.chosen.md").read_text())
    arms = {"no_skill": None, "current": scorer.seed_body, "gepa": chosen}
    res = {k: scorer.mean(v, tasks, a.repeats, f"test-{k}", a.workers)
           for k, v in arms.items() if k != "gepa" or chosen != scorer.seed_body}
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
        s.add_argument("--tasks", type=Path, required=True)
        s.add_argument("--scorer", required=True)
        s.add_argument("--out", type=Path, required=True)
        s.add_argument("--max-usd", type=float, required=True, help="hard stop for this command")
        s.add_argument("--workers", type=int, default=4)
        s.add_argument("--timeout", type=int, default=1800)
        if name == "test":
            s.add_argument("--repeats", type=int, default=3)
        else:
            s.add_argument("--max-evals", type=int, default=60)
            s.add_argument("--minibatch", type=int, default=3)
            s.add_argument("--confirm-repeats", type=int, default=2)
            s.add_argument("--max-growth", type=float, default=1.1)
            s.add_argument("--reflection-model", default="claude-opus-5-6")
            s.add_argument("--seed", type=int, default=0)
    return p


if __name__ == "__main__":
    args = parser().parse_args()
    args.skill = args.skill.resolve()
    print(json.dumps((run_optimize if args.cmd == "optimize" else run_test)(args), indent=2))

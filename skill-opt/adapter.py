"""SkillOpt environment for the skills in this repo, scored by the shared tests in skill-evals/.

SkillOpt trains one Markdown document. Here that document is the *body* of one
SKILL.md. The frontmatter, the skill's other files and the rest of the pack are
copied in unchanged, so the agent sees what Claude Code would load.
"""
import json
import os
import shutil
import sys
import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skillopt.datasets.base import SplitDataLoader
from skillopt.envs.base import EnvAdapter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "skill-evals"))

import claude_metered  # noqa: E402
import evalkit  # noqa: E402

PASS = 0.999
MAX_OBS = 2000


class RolloutError(RuntimeError):
    """The agent did not run. Never scored, because it says nothing about the skill."""


# ── Skill files ─────────────────────────────────────────────────────────────

def split_skill(text):
    """Return (frontmatter including fences, body)."""
    if text.startswith("---\n"):
        end = text.index("\n---\n", 4) + len("\n---\n")
        return text[:end], text[end:].lstrip("\n")
    return "", text


def write_pack(skill_dir, body, dest):
    """Copy the whole skills folder to `dest`, with `body` as this skill's SKILL.md body."""
    skill_dir = Path(skill_dir)
    shutil.copytree(skill_dir.parent, dest)
    head, _ = split_skill((skill_dir / "SKILL.md").read_text(encoding="utf-8"))
    Path(dest, skill_dir.name, "SKILL.md").write_text(f"{head}\n{body}", encoding="utf-8")


# ── One rollout ─────────────────────────────────────────────────────────────

def to_conversation(prompt, home):
    """Read Claude Code's saved session files into the records SkillOpt's reflection reads."""
    rows, calls = [{"role": "user", "content": prompt}], {}
    files = sorted(Path(home, ".claude", "projects").glob("*/*.jsonl"), key=lambda p: p.stat().st_mtime)
    for line in (line for f in files for line in f.read_text(encoding="utf-8", errors="replace").splitlines()):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        content = (event.get("message") or {}).get("content")
        if event.get("type") not in ("assistant", "user") or not isinstance(content, list):
            continue
        for block in content:
            if block.get("type") == "text" and event["type"] == "assistant":
                rows.append({"role": "assistant", "content": block["text"]})
            elif block.get("type") == "tool_use":
                row = {"type": "tool_call", "cmd": f"{block['name']}({json.dumps(block['input'])[:MAX_OBS]})", "obs": ""}
                calls[block["id"]] = row
                rows.append(row)
            elif block.get("type") == "tool_result" and block.get("tool_use_id") in calls:
                obs = block.get("content")
                text = obs if isinstance(obs, str) else json.dumps(obs)
                calls[block["tool_use_id"]]["obs"] = text[:MAX_OBS]
    return rows


def rollout_once(task, body, out_dir, cfg):
    """Run and grade one task with the shared runner, which sandboxes the agent and the scoring."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    done = out_dir / "result.json"
    if done.exists():
        return json.loads(done.read_text(encoding="utf-8"))
    arm = f"so-{uuid.uuid4().hex[:8]}"  # short, because the sandbox puts sockets under it
    call, cost = claude_metered.reserve(), None
    try:
        with tempfile.TemporaryDirectory(prefix="skillpack_") as tmp:
            write_pack(cfg["skill_dir"], body, Path(tmp, "skills"))
            graded = evalkit.run(evalkit.all_tasks()[task["id"]], arm, Path(tmp, "skills"), 1,
                                 cfg["target_model"], cfg["target_effort"], claude_metered.call_cap())
        if graded is None:
            raise RolloutError(f"{task['id']}: the agent run failed; the reason is printed above")
        cost = graded["usage"].get("cost_usd")
        if graded.get("error"):
            raise RolloutError(f"grading {task['id']} failed: {graded['error']}")
    except evalkit.OverBudget as e:  # not scored, but paid for
        cost = json.loads(str(e))["cost_usd"]
        print(f"  LOST: {e}", flush=True)
        row = {"lost": True, "cost_usd": cost}
        done.write_text(json.dumps(row), encoding="utf-8")
        return row
    except evalkit.isolate.NotIsolated:
        cost = 0.0  # refused before anything ran
        raise
    finally:
        claude_metered.settle(call, cost, "rollout")
    base = evalkit.RUNS.resolve() / arm / task["id"] / "t1"
    row = {"score": graded["score"], "feedback": evalkit.feedback(graded), "cost_usd": cost,
           "turns": graded["usage"].get("turns", 0), "nudges": graded["nudges"], "run_dir": str(base)}
    conversation = to_conversation((base / "prompt.txt").read_text(encoding="utf-8"), base / "home")
    if len(conversation) == 1:
        raise RolloutError(f"{task['id']}: no transcript under {base / 'home'}, so SkillOpt could not learn from it")
    conversation.append({"role": "system", "content": f"Score {row['score']:.2f}. {row['feedback']}"})
    (out_dir / "conversation.json").write_text(json.dumps(conversation, indent=1), encoding="utf-8")
    done.write_text(json.dumps(row), encoding="utf-8")
    return row


def run_batch(tasks, body, out_root, cfg, repeats):
    """Run every task `repeats` times and average, so one lucky run cannot win.

    Runs lost to the per-run limit are left out of the average. A task with no scored
    run stops everything, because averages over different tasks can't be compared.
    """
    pred = Path(out_root, "predictions")
    jobs = [(t, r) for t in tasks for r in range(repeats)]

    def job(item):
        task, r = item
        # Repeat 0 goes where SkillOpt's reflection looks for the transcript.
        return rollout_once(task, body, pred / task["id"] / (f"repeat{r}" if r else ""), cfg)

    with ThreadPoolExecutor(max_workers=cfg["workers"]) as pool:
        rows = list(pool.map(job, jobs))
    results = []
    for i, task in enumerate(tasks):
        every = rows[i * repeats:(i + 1) * repeats]
        mine = [m for m in every if not m.get("lost")]
        if not mine:
            raise RolloutError(f"{task['id']}: every run hit the per-run limit. Raise --call-cap-usd")
        worst = min(mine, key=lambda m: m["score"])
        scores = [m["score"] for m in mine]
        results.append({
            "id": task["id"], "task_type": task["task_type"], "task_description": task["prompt"],
            "hard": int(min(scores) >= PASS), "soft": sum(scores) / len(scores), "scores": scores,
            "fail_reason": "" if min(scores) >= PASS else worst["feedback"],
            "cost_usd": sum(m["cost_usd"] or 0 for m in every), "lost_runs": len(every) - len(mine),
            "n_turns": sum(m["turns"] or 0 for m in mine) / len(mine),
        })
    return results


# ── SkillOpt classes ────────────────────────────────────────────────────────

class SkillTaskLoader(SplitDataLoader):
    def __init__(self, skill, seed):
        super().__init__(split_mode="split_dir", seed=seed)
        self.skill = skill

    def setup(self, cfg):
        # The final test must stay unseen, so training never loads it.
        if os.environ.get("SKILL_EVAL_HELDOUT"):
            raise ValueError("unset SKILL_EVAL_HELDOUT: training must not see the final test tasks")
        self._splits = {"test": []}
        for split in ("train", "val"):
            self._splits[split] = [
                {"id": t["id"], "task_type": t["skill"], "prompt": (t["dir"] / "prompt.md").read_text(encoding="utf-8")}
                for t in evalkit.select(f"{self.skill}/{split}")]


class SkillPackAdapter(EnvAdapter):
    def __init__(self, skill_dir, target_model, target_effort="", workers=2,
                 eval_repeats=3, analyst_workers=2, failure_only=False, minibatch_size=2,
                 edit_budget=3, seed=42):
        self.rollout_cfg = {"skill_dir": skill_dir, "target_model": target_model, "target_effort": target_effort,
                            "workers": int(workers)}
        self.eval_repeats = int(eval_repeats)
        self.analyst_workers, self.failure_only = analyst_workers, failure_only
        self.minibatch_size, self.edit_budget = minibatch_size, edit_budget
        self.dataloader = SkillTaskLoader(Path(skill_dir).name, seed)

    def setup(self, cfg):
        super().setup(cfg)
        self.dataloader.setup(cfg)

    def get_dataloader(self):
        return self.dataloader

    def build_env_from_batch(self, batch, **kwargs):
        repeats = 1 if batch.phase == "train" else self.eval_repeats
        return [{**t, "repeats": repeats} for t in batch.payload or []]

    def build_train_env(self, batch_size, seed, **kwargs):
        return self.build_env_from_batch(self.dataloader.build_train_batch(batch_size=batch_size, seed=seed, **kwargs))

    def build_eval_env(self, env_num, split, seed, **kwargs):
        return self.build_env_from_batch(
            self.dataloader.build_eval_batch(env_num=env_num, split=split, seed=seed, **kwargs))

    def rollout(self, env_manager, skill_content, out_dir, **kwargs):
        repeats = env_manager[0]["repeats"] if env_manager else 1
        return run_batch(env_manager, skill_content, out_dir, self.rollout_cfg, repeats)

    def get_task_types(self):
        return sorted({t["task_type"] for t in self.dataloader.train_items + self.dataloader.val_items})

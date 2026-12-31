"""SkillOpt environment for the skills in this repo.

SkillOpt trains one Markdown document. Here that document is the *body* of one
SKILL.md. The frontmatter and the skill's other files are copied in unchanged, so
the agent sees the skill as Claude Code would load it.

Provisional task format, until the shared tests land. Only `prepare` and `grade`
know about it:

    <split>/<task-id>/task.json   {"prompt": "...", "task_type": "..."}
    <split>/<task-id>/files/      starting workspace (optional)
    <split>/<task-id>/grade.py    grade.py <workspace> <transcript.json>
                                  prints {"score": 0..1, "feedback": "..."}
"""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skillopt.datasets.base import SplitDataLoader
from skillopt.envs.base import EnvAdapter

HERE = Path(__file__).resolve().parent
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


def install_skill(skill_dir, body, workspace):
    """Copy the skill and the pack's shared files, with `body` as the SKILL.md body."""
    skill_dir = Path(skill_dir)
    dest = Path(workspace, ".claude", "skills")
    shutil.copytree(skill_dir, dest / skill_dir.name)
    shared = skill_dir.parent / "_shared"
    if shared.is_dir():
        shutil.copytree(shared, dest / "_shared")
    head, _ = split_skill((skill_dir / "SKILL.md").read_text(encoding="utf-8"))
    (dest / skill_dir.name / "SKILL.md").write_text(f"{head}\n{body}", encoding="utf-8")


# ── Task format ─────────────────────────────────────────────────────────────

def load_tasks(split_path):
    tasks = []
    for spec in sorted(Path(split_path).glob("*/task.json")):
        data = json.loads(spec.read_text(encoding="utf-8"))
        tasks.append({"id": spec.parent.name, "dir": str(spec.parent.resolve()),
                      "prompt": data["prompt"], "task_type": data.get("task_type", "task")})
    return tasks


def prepare(task, workspace):
    files = Path(task["dir"], "files")
    if files.is_dir():
        shutil.copytree(files, workspace, dirs_exist_ok=True)


def grade(task, workspace, transcript_path):
    proc = subprocess.run([sys.executable, str(Path(task["dir"], "grade.py")), str(workspace), str(transcript_path)],
                          capture_output=True, text=True, timeout=300)
    if proc.returncode != 0:
        raise RolloutError(f"grader failed for {task['id']}: {proc.stderr[-1000:]}")
    result = json.loads(proc.stdout.strip().splitlines()[-1])
    return min(1.0, max(0.0, float(result["score"]))), str(result.get("feedback", ""))


# ── One rollout ─────────────────────────────────────────────────────────────

def to_conversation(prompt, stdout):
    """Turn Claude Code's stream-json into the records SkillOpt's reflection reads."""
    rows, calls, result = [{"role": "user", "content": prompt}], {}, None
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "result":
            result = event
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
    return rows, result


def run_agent(prompt, workspace, cfg):
    cmd = [sys.executable, str(HERE / "claude_metered.py"), "-p", "--output-format", "stream-json", "--verbose",
           "--model", cfg["target_model"], "--effort", cfg["target_effort"],
           "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
           "--permission-mode", "dontAsk", "--allowedTools", cfg["allowed_tools"]]
    env = {**os.environ, "SKILLOPT_ROLE": "rollout"}
    proc = subprocess.Popen(cmd, cwd=workspace, env=env, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, encoding="utf-8", errors="replace", start_new_session=True)
    try:
        out, err = proc.communicate(prompt, timeout=cfg["exec_timeout"])
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
        raise RolloutError(f"agent passed the {cfg['exec_timeout']}s limit")
    conversation, result = to_conversation(prompt, out)
    # A run stopped by its own budget is a real outcome; any other error is not.
    subtype = (result or {}).get("subtype", "")
    if result is None or (result.get("is_error") and not subtype.startswith("error_max")):
        detail = (result or {}).get("result") or err.strip() or f"exit {proc.returncode}"
        raise RolloutError(str(detail)[:1000])
    return conversation, result


def rollout_once(task, body, out_dir, cfg):
    """Prepare, run and grade one task. `body=None` means no skill."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    done = out_dir / "result.json"
    if done.exists():
        return json.loads(done.read_text(encoding="utf-8"))
    # The workspace sits outside the repo so the agent cannot find tasks or graders.
    with tempfile.TemporaryDirectory(prefix="skilltask_") as ws:
        prepare(task, ws)
        if body is not None:
            install_skill(cfg["skill_dir"], body, ws)
        conversation, result = run_agent(task["prompt"], ws, cfg)
        transcript = out_dir / "conversation.json"
        transcript.write_text(json.dumps(conversation, indent=1), encoding="utf-8")
        score, feedback = grade(task, ws, transcript)
    conversation.append({"role": "system", "content": f"Score {score:.2f}. {feedback}"})
    transcript.write_text(json.dumps(conversation, indent=1), encoding="utf-8")
    row = {"score": score, "feedback": feedback, "cost_usd": result.get("total_cost_usd"),
           "turns": result.get("num_turns")}
    done.write_text(json.dumps(row), encoding="utf-8")
    return row


def run_batch(tasks, body, out_root, cfg, repeats):
    """Run every task `repeats` times and average, so one lucky run cannot win."""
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
        mine = rows[i * repeats:(i + 1) * repeats]
        scores = [m["score"] for m in mine]
        results.append({
            "id": task["id"], "task_type": task["task_type"], "task_description": task["prompt"],
            "hard": int(min(scores) >= PASS), "soft": sum(scores) / len(scores), "scores": scores,
            "fail_reason": "" if min(scores) >= PASS else mine[0]["feedback"],
            "cost_usd": sum(m["cost_usd"] or 0 for m in mine), "n_turns": sum(m["turns"] or 0 for m in mine) / repeats,
        })
    return results


# ── SkillOpt classes ────────────────────────────────────────────────────────

class SkillTaskLoader(SplitDataLoader):
    def load_split_items(self, split_path):
        # The final test must stay unseen, so training never even loads it.
        if Path(split_path).name == "test":
            return []
        tasks = load_tasks(split_path)
        if not tasks:
            raise FileNotFoundError(f"no */task.json under {split_path}")
        return tasks


class SkillPackAdapter(EnvAdapter):
    def __init__(self, skill_dir, split_dir, target_model, target_effort="medium", allowed_tools="", workers=2,
                 exec_timeout=900, eval_repeats=3, analyst_workers=2, failure_only=False, minibatch_size=2,
                 edit_budget=3, seed=42):
        self.rollout_cfg = {"skill_dir": skill_dir, "target_model": target_model, "target_effort": target_effort,
                            "allowed_tools": allowed_tools, "workers": int(workers), "exec_timeout": int(exec_timeout)}
        self.eval_repeats = int(eval_repeats)
        self.analyst_workers, self.failure_only = analyst_workers, failure_only
        self.minibatch_size, self.edit_budget = minibatch_size, edit_budget
        self.dataloader = SkillTaskLoader(split_dir=split_dir, split_mode="split_dir", seed=seed)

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

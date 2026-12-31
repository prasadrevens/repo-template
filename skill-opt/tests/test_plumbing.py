"""End-to-end check on the real tasks with a fake `claude`: no model calls, no cost."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def train(out, tmp_path, cap, claude=ROOT / "tests" / "fake_claude.py", over_budget=False, **env):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    shutil.copy(claude, bin_dir / "claude")  # a copy, because the sandbox hides a link into the home folder
    if over_budget:
        fake = bin_dir / "claude"
        fake.write_text(fake.read_text().replace("OVER_BUDGET = False", "OVER_BUDGET = True"))
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "ANTHROPIC_API_KEY": "fake-key",
           "SKILL_EVAL_RUNS": tempfile.mkdtemp(dir="/tmp", prefix="e"), **env}  # socket paths must stay short
    return subprocess.run(
        [sys.executable, str(ROOT / "train.py"), "--skill", "security-agent", "--out", str(out), "--cap-usd", str(cap),
         "--set", "train.num_epochs=1"], capture_output=True, text=True, timeout=300, env=env)


def test_accepts_a_better_skill(tmp_path):
    original = (ROOT.parent / ".claude/skills/security-agent/SKILL.md").read_text()
    out = tmp_path / "run"
    p = train(out, tmp_path, 40)
    assert p.returncode == 0, p.stdout[-3000:] + p.stderr[-3000:]
    learned = (out / "optimized-pack/security-agent/SKILL.md").read_text()
    assert "MAGIC-RULE" in learned
    assert learned.startswith(original[:original.index("\n---\n", 4)])  # frontmatter untouched
    assert (out / "optimized-pack/_shared/CONVENTIONS.md").exists()
    rows = [json.loads(f.read_text()) for f in out.rglob("result.json")]
    assert rows and all(r["nudges"] == 1 for r in rows)
    assert "Failed checks" in next(out.rglob("conversation.json")).read_text()  # the optimizer sees why
    roles = [json.loads(x).get("role") for x in (out / "ledger.jsonl").read_text().splitlines()]
    assert {"optimizer", "rollout"} <= set(roles)  # both are metered


def test_cap_stops_the_run(tmp_path):
    p = train(tmp_path / "run", tmp_path, 0.5)
    assert p.returncode != 0 and "SPENDING CAP" in p.stdout + p.stderr
    assert not (tmp_path / "run/optimized-pack").exists()


def test_agent_error_is_not_a_score(tmp_path):
    broken = tmp_path / "broken"
    broken.write_text('#!/bin/sh\necho \'{"type":"result","subtype":"success","is_error":true,'
                      '"result":"Not signed in"}\'\nexit 1\n')
    broken.chmod(0o755)
    p = train(tmp_path / "run", tmp_path, 10, claude=broken)
    assert p.returncode != 0 and "Not signed in" in p.stderr


def test_refuses_heldout_tasks(tmp_path):
    p = train(tmp_path / "run", tmp_path, 10, SKILL_EVAL_HELDOUT="/nonexistent")
    assert p.returncode != 0 and "must not see" in p.stderr


def test_optimizer_calls_cannot_have_tools(tmp_path):
    env = {**os.environ, "SKILLOPT_LEDGER": str(tmp_path / "l.jsonl"), "SKILLOPT_CAP_USD": "10"}
    p = subprocess.run([sys.executable, str(ROOT / "claude_metered.py"), "-p", "--tools", "Bash"], env=env,
                       capture_output=True, text=True)
    assert p.returncode != 0 and "no tools" in p.stderr and not (tmp_path / "l.jsonl").exists()


def test_over_budget_runs_are_paid_for_but_not_scored(tmp_path):
    p = train(tmp_path / "run", tmp_path, 40, over_budget=True)
    assert p.returncode != 0 and "every run hit the per-run limit" in p.stderr
    costs = [json.loads(x).get("cost") for x in (tmp_path / "run/ledger.jsonl").read_text().splitlines()]
    assert 2.05 in costs

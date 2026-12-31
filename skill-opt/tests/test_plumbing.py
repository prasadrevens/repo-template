"""End-to-end check with a fake `claude`: no model calls, no cost."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FAKE = ROOT / "tests" / "fake_claude.py"
GRADER = """import json, pathlib, sys
ok = pathlib.Path(sys.argv[1], "answer.txt").read_text() == "good"
print(json.dumps({"score": 1.0 if ok else 0.25, "feedback": "" if ok else "answer was not good"}))
"""


@pytest.fixture
def tasks(tmp_path):
    for split in ("train", "val", "test"):
        for n in (1, 2):
            d = tmp_path / "tasks" / split / f"{split}-{n}"
            d.mkdir(parents=True)
            (d / "task.json").write_text(json.dumps({"prompt": "Write answer.txt", "task_type": "demo"}))
            (d / "grade.py").write_text(GRADER)
    return tmp_path / "tasks"


def run(script, *args, **env):
    return subprocess.run([sys.executable, str(ROOT / script), *map(str, args)], capture_output=True, text=True,
                          timeout=300, env={**os.environ, "SKILLOPT_CLAUDE_BIN": str(FAKE), **env})


def train(tasks, out, cap):
    return run("train.py", "--skill", "security-agent", "--tasks", tasks, "--out", out, "--cap-usd", cap,
               "--set", "train.num_epochs=1")


def test_train_then_evaluate(tasks, tmp_path):
    original = (ROOT.parent / ".claude/skills/security-agent/SKILL.md").read_text()
    p = train(tasks, tmp_path / "run", 10)
    assert p.returncode == 0, p.stdout[-3000:] + p.stderr[-3000:]
    learned = (tmp_path / "run" / "SKILL.md").read_text()
    assert "MAGIC-RULE" in learned
    assert learned.startswith(original[:original.index("\n---\n", 4)])  # frontmatter untouched
    assert "test-1" not in "".join(str(f) for f in (tmp_path / "run").rglob("*"))  # test never run
    roles = [json.loads(x).get("role") for x in (tmp_path / "run/ledger.jsonl").read_text().splitlines()]
    assert {"optimizer", "rollout"} <= set(roles)  # both are metered

    p = run("evaluate.py", "--skill", "security-agent", "--tasks", tasks, "--optimized", tmp_path / "run/SKILL.md",
            "--out", tmp_path / "eval", "--cap-usd", 40, "--repeats", 2)
    assert p.returncode == 0, p.stderr[-3000:]
    s = json.loads((tmp_path / "eval/summary.json").read_text())
    assert (s["no skill"]["mean"], s["current"]["mean"], s["optimized"]["mean"]) == (0.25, 0.25, 1.0)


def test_cap_stops_the_run(tasks, tmp_path):
    p = train(tasks, tmp_path / "run", 0.5)
    assert p.returncode != 0
    assert "SPENDING CAP" in p.stdout + p.stderr
    assert not (tmp_path / "run/SKILL.md").exists()


def test_agent_error_is_not_a_score(tasks, tmp_path):
    broken = tmp_path / "broken"
    broken.write_text('#!/bin/sh\necho \'{"type":"result","subtype":"success","is_error":true,"result":"Not signed in"}\'\nexit 1\n')
    broken.chmod(0o755)
    p = run("train.py", "--skill", "security-agent", "--tasks", tasks, "--out", tmp_path / "run", "--cap-usd", 10,
            SKILLOPT_CLAUDE_BIN=str(broken))
    assert p.returncode != 0 and "Not signed in" in p.stderr

"""Runs real GEPA end to end with a fake scorer and a fake reflection model."""
import json, subprocess, sys
from pathlib import Path
import pytest
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import optimize_skill as o

BODY = "# Demo\nAlways run the tests.\n" + "Filler rule.\n" * 20


@pytest.fixture
def env(tmp_path):
    skill = tmp_path / "skills" / "demo"
    skill.mkdir(parents=True)
    (tmp_path / "skills" / "_shared").mkdir()
    (skill / "SKILL.md").write_text("---\nname: demo\ndescription: d\n---\n" + BODY)
    base = ["--skill", str(skill), "--out", str(tmp_path / "out"), "--evalkit", str(HERE / "fake_evalkit.py")]
    return lambda cmd, *extra: o.parser().parse_args([cmd, *base, *extra])


def test_improves_then_tests(env, monkeypatch):
    monkeypatch.setenv("SKILL_EVAL_HELDOUT", "x")  # must be hidden while optimizing
    prompts = []
    def lm(p):
        prompts.append(str(p)); return "```\n" + BODY.replace("Filler rule.\n", "", 5) + "Plan a ROLLBACK.\n```"
    r = o.run_optimize(env("optimize", "--max-usd", "5", "--max-evals", "20"), lm)
    assert r["accepted"] and r["confirm_val_best"] == 1.0
    assert "missing ROLLBACK" in prompts[0]
    calls = [json.loads(l) for l in (env("test", "--max-usd", "1").out / "calls.jsonl").read_text().splitlines()]
    assert not any(c["task"].startswith("test") for c in calls)
    assert calls
    t = o.run_test(env("test", "--max-usd", "5", "--repeats", "1"))
    assert t["arms"]["no_skill"]["mean"] == 0 and t["arms"]["gepa"]["mean"] == 1
    assert t["arms"]["current"]["mean"] == pytest.approx(1 / 3)


def test_oversized_rewrite_keeps_seed(env):
    r = o.run_optimize(env("optimize", "--max-usd", "5", "--max-evals", "20"),
                       lambda p: "```\n" + BODY * 2 + "ROLLBACK\n```")
    assert not r["accepted"] and r["chosen_chars"] == r["seed_chars"]


def test_dollar_cap_stops_run(env):
    n = []
    a = env("optimize", "--max-usd", "0.07", "--max-evals", "500")
    try:
        o.run_optimize(a, lambda p: n.append(1) or "```\n" + BODY + f"note {len(n)}\n```")
    except o.BudgetExceeded:
        pass
    assert len((a.out / "calls.jsonl").read_text().splitlines()) <= 7 + a.workers


def test_scorer_crash_is_not_a_score(env, monkeypatch):
    a = env("optimize", "--max-usd", "1")
    monkeypatch.setenv("FAKE_CRASH", "1")
    with pytest.raises(Exception, match="scorer failed"):
        o.run_optimize(a, lambda p: "x")


def test_real_evalkit_lists_pilot_tasks():
    for skill in ("coding-agent", "qa-agent", "security-agent"):
        assert all(o.load_tasks(o.EVALKIT, skill, ("train", "val"), heldout=False).values())


def test_refused_lock_is_not_retried(env, monkeypatch):
    a = env("optimize", "--max-usd", "1", "--workers", "1")
    monkeypatch.setenv("FAKE_CRASH", "3")
    with pytest.raises(Exception, match="refused to run unlocked"):
        o.run_optimize(a, lambda p: "x")


@pytest.mark.parametrize("change,reused", [({}, True), ({"model": "other"}, False), ({"skills_sha256": "x"}, False),
                                           ({"trial": 1}, False)])
def test_baseline_reuse_needs_exact_match(tmp_path, change, reused):
    sys.path.insert(0, str(o.EVALKIT.parent))
    import evalkit
    pack = o.EVALKIT.parents[1] / ".claude" / "skills"
    version = subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip()
    f = tmp_path / "b.jsonl"
    f.write_text("\n".join(json.dumps({"split": "test", "task": "t", "arm": "current", "trial": n, "score": n / 2,
        "model": "claude-opus-5-6", "effort": "default", "claude_version": version,
        "skills_sha256": evalkit.tree_hash(pack), **change}) for n in (1, 2)))
    a = o.parser().parse_args(["test", "--skill", str(pack / "qa-agent"), "--out", str(tmp_path), "--max-usd", "1",
                               "--repeats", "2", "--baseline", str(f)])
    got = o.reuse_baseline(a, ["t"])
    assert ("current" in got) == reused and "placebo" not in got
    if reused:
        assert got["current"]["mean"] == 0.75


def test_run_stopped_at_cost_limit_counts_cost_not_score(env, monkeypatch):
    a = env("optimize", "--max-usd", "1")
    a.out.mkdir()
    monkeypatch.setenv("FAKE_CRASH", "4")
    budget = o.Budget(1)
    with pytest.raises(o.BudgetExceeded):
        o.Scorer(a, budget, heldout=False)(BODY, "train0", "x")
    assert budget.spent == 0.5 and not (a.out / "calls.jsonl").exists()

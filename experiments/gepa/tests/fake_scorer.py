"""Stand-in scorer for the plumbing test. It calls no model, so its scores mean nothing."""
import argparse, json, pathlib
p = argparse.ArgumentParser()
p.add_argument("--task-file"); p.add_argument("--skill-dir"); p.add_argument("--no-skill", action="store_true")
a = p.parse_args()
task = json.loads(pathlib.Path(a.task_file).read_text())
text = "" if a.no_skill else (pathlib.Path(a.skill_dir) / "SKILL.md").read_text()
if not a.no_skill:
    assert (pathlib.Path(a.skill_dir).parent / "_shared").is_dir()
ok = task["needs"] in text
print(json.dumps({"score": 1.0 if ok else 0.0, "feedback": "" if ok else f"missing {task['needs']}", "cost_usd": 0.01}))

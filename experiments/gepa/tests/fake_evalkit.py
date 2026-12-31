"""Stand-in for skill-evals/evalkit.py. It calls no model, so its scores mean nothing."""
import argparse, json, os, pathlib, sys

if sys.argv[1] == "list":
    for split in ("train", "val") + (("test",) if os.environ.get("SKILL_EVAL_HELDOUT") else ()):
        for i in range(3):
            print(f"demo/{split}/{split}{i}")
    sys.exit()
p = argparse.ArgumentParser()
p.add_argument("cmd"); p.add_argument("task"); p.add_argument("--skills"); p.add_argument("--model"); p.add_argument("--max-usd", type=float, required=True)
p.add_argument("--no-skill", action="store_true")
a = p.parse_args()
if os.environ.get("FAKE_CRASH") == "4":
    print(json.dumps({"error": "cost limit", "cost_usd": 0.5}))
    sys.exit(4)
if os.environ.get("FAKE_CRASH"):
    sys.exit(int(os.environ["FAKE_CRASH"]) if os.environ["FAKE_CRASH"] == "3" else 2)
text = ""
if not a.no_skill:
    pack = pathlib.Path(a.skills)
    assert (pack / "_shared").is_dir()
    text = (pack / "demo" / "SKILL.md").read_text()
need = "run the tests" if a.task.endswith("0") else "ROLLBACK"
ok = need in text
print(json.dumps({"score": float(ok), "feedback": "" if ok else f"missing {need}", "cost_usd": 0.01}))

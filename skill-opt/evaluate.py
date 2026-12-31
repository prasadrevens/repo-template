#!/usr/bin/env python3
"""Final test: no skill, current skill and optimized skill on the held-out tasks.

  python skill-opt/evaluate.py --skill qa-agent --tasks <dir> --optimized <SKILL.md> --out <dir> --cap-usd 10

Run it once per optimized skill, after training. Tuning on its result spoils the test.
"""
import argparse
import json
import os
import statistics
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from adapter import load_tasks, run_batch, split_skill  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--skill", required=True)
    p.add_argument("--tasks", required=True)
    p.add_argument("--optimized", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--cap-usd", type=float, required=True)
    p.add_argument("--call-cap-usd", type=float, default=1.0)
    p.add_argument("--repeats", type=int, default=5)
    a = p.parse_args()

    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    os.environ.update(SKILLOPT_LEDGER=str(out / "ledger.jsonl"), SKILLOPT_CAP_USD=str(a.cap_usd),
                      SKILLOPT_CALL_CAP_USD=str(a.call_cap_usd))
    conf = yaml.safe_load((HERE / "config.yaml").read_text(encoding="utf-8"))
    skill_dir = HERE.parent / ".claude" / "skills" / a.skill
    cfg = {"skill_dir": skill_dir, "target_model": conf["model"]["target"],
           **{k: conf["env"][k] for k in ("target_effort", "allowed_tools", "workers", "exec_timeout")}}

    tasks = load_tasks(Path(a.tasks, "test"))
    if not tasks:
        sys.exit("no test tasks found")
    arms = {"no skill": None,
            "current": split_skill((skill_dir / "SKILL.md").read_text(encoding="utf-8"))[1],
            "optimized": split_skill(Path(a.optimized).read_text(encoding="utf-8"))[1]}
    summary = {}
    for arm, body in arms.items():
        rows = run_batch(tasks, body, out / arm.replace(" ", "_"), cfg, a.repeats)
        scores = [s for r in rows for s in r["scores"]]
        summary[arm] = {"mean": statistics.mean(scores), "sd": statistics.pstdev(scores), "runs": len(scores),
                        "cost_usd_per_run": sum(r["cost_usd"] for r in rows) / len(scores),
                        "per_task": {r["id"]: r["scores"] for r in rows}}
        s = summary[arm]
        print(f"{arm:10} mean {s['mean']:.3f}  sd {s['sd']:.3f}  n={s['runs']}  ${s['cost_usd_per_run']:.2f}/run")
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Optimize one skill with SkillOpt.

  python skill-opt/train.py --skill qa-agent --tasks <dir with train/ val/ test/> --out <dir> --cap-usd 15
"""
import argparse
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import scripts.train as skillopt_train  # noqa: E402  (installed with skillopt)

from adapter import SkillPackAdapter, split_skill  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--skill", required=True)
    p.add_argument("--tasks", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--cap-usd", type=float, required=True, help="hard cap for the whole run")
    p.add_argument("--call-cap-usd", type=float, default=1.0)
    p.add_argument("--set", nargs="*", default=[], metavar="section.key=value", help="extra SkillOpt settings")
    a = p.parse_args()

    skill_dir = HERE.parent / ".claude" / "skills" / a.skill
    head, body = split_skill((skill_dir / "SKILL.md").read_text(encoding="utf-8"))
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    seed = out / "initial_body.md"
    seed.write_text(body, encoding="utf-8")

    os.environ.update(SKILLOPT_LEDGER=str(out / "ledger.jsonl"), SKILLOPT_CAP_USD=str(a.cap_usd),
                      SKILLOPT_CALL_CAP_USD=str(a.call_cap_usd))
    skillopt_train._ENV_REGISTRY["skillpack"] = SkillPackAdapter
    sys.argv = ["skillopt-train", "--config", str(HERE / "config.yaml"), "--cfg-options",
                f"env.skill_dir={skill_dir}", f"env.split_dir={Path(a.tasks).resolve()}",
                f"env.skill_init={seed}", f"env.out_root={out}",
                f"model.claude_code_exec_path={HERE / 'claude_metered.py'}", *a.set]
    skillopt_train.main()

    best = out / "best_skill.md"
    (out / "SKILL.md").write_text(f"{head}\n{best.read_text(encoding='utf-8')}", encoding="utf-8")
    print(f"Optimized skill: {out / 'SKILL.md'}")


if __name__ == "__main__":
    main()

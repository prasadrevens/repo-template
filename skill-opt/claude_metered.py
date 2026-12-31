#!/usr/bin/env python3
"""Run `claude` with a spending cap shared by every call in a SkillOpt run.

SkillOpt (optimizer) and the adapter (rollouts) both call this instead of `claude`.
Each call reserves its per-call limit first, so parallel or killed calls cannot
push the total past the cap. Costs come from Claude Code's own `total_cost_usd`.

Environment:
  SKILLOPT_LEDGER         JSONL file recording every call (required)
  SKILLOPT_CAP_USD        total cap for the ledger (required)
  SKILLOPT_CALL_CAP_USD   per-call cap, default 1.00
  SKILLOPT_CLAUDE_BIN     real binary, default `claude`
"""
import fcntl
import json
import os
import subprocess
import sys
import uuid

REFUSED = 75


def spent(lines):
    """Finished calls at real cost; unfinished ones at their full reservation."""
    open_calls, total = {}, 0.0
    for line in lines:
        row = json.loads(line)
        if row["event"] == "start":
            open_calls[row["id"]] = row["reserve"]
        else:
            reserve = open_calls.pop(row["id"], 0.0)
            total += reserve if row["cost"] is None else row["cost"]
    return total + sum(open_calls.values())


def ledger_total(path):
    if not os.path.exists(path):
        return 0.0
    with open(path, encoding="utf-8") as f:
        return spent(f)


def reported_cost(stdout):
    """Cost from the last result event, or None when there is none."""
    for line in reversed(stdout.splitlines()):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("type") == "result":
            return row.get("total_cost_usd")
    return None


def main():
    ledger = os.environ["SKILLOPT_LEDGER"]
    cap = float(os.environ["SKILLOPT_CAP_USD"])
    reserve = float(os.environ.get("SKILLOPT_CALL_CAP_USD", "1.00"))
    call = uuid.uuid4().hex
    os.makedirs(os.path.dirname(os.path.abspath(ledger)), exist_ok=True)

    with open(ledger, "a+", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        total = spent(f)
        if total + reserve > cap:
            print(f"SPENDING CAP: ${total:.2f} used or reserved, ${reserve:.2f} more would pass ${cap:.2f}",
                  file=sys.stderr)
            return REFUSED
        f.write(json.dumps({"event": "start", "id": call, "reserve": reserve}) + "\n")

    cmd = [os.environ.get("SKILLOPT_CLAUDE_BIN", "claude"), "--max-budget-usd", str(reserve), *sys.argv[1:]]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    row = {"event": "end", "id": call, "cost": reported_cost(proc.stdout), "exit": proc.returncode,
           "role": os.environ.get("SKILLOPT_ROLE", "optimizer")}
    with open(ledger, "a", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write(json.dumps(row) + "\n")
    sys.stdout.write(proc.stdout)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())

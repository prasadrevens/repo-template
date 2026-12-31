#!/usr/bin/env python3
"""Spending cap for a SkillOpt run, plus the `claude` command its optimizer uses.

Optimizer calls run this file instead of `claude`. They get no tools, so they can
only read their prompt and reply. Agent runs go through skill-evals/evalkit.py,
which sandboxes them; the adapter records their cost here with reserve/settle.

Environment:
  SKILLOPT_LEDGER         JSONL file recording every call (required)
  SKILLOPT_CAP_USD        total cap for the ledger (required)
  SKILLOPT_CALL_CAP_USD   reserved per call, and a hard limit for optimizer calls. Default 1.00
"""
import fcntl
import json
import os
import subprocess
import sys
import uuid

REFUSED = 75


class SpendingCap(RuntimeError):
    pass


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


def reserve():
    """Record the start of a call and return its id. Raises SpendingCap when the cap would be passed."""
    path, cap = os.environ["SKILLOPT_LEDGER"], float(os.environ["SKILLOPT_CAP_USD"])
    amount = float(os.environ.get("SKILLOPT_CALL_CAP_USD", "1.00"))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a+", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        total = spent(f)
        if total + amount > cap:
            raise SpendingCap(f"SPENDING CAP: ${total:.2f} used or reserved, ${amount:.2f} more would pass ${cap:.2f}")
        call = uuid.uuid4().hex
        f.write(json.dumps({"event": "start", "id": call, "reserve": amount}) + "\n")
    return call


def settle(call, cost, role):
    """Record the end of a call. `cost=None` (unknown) keeps the whole reservation."""
    with open(os.environ["SKILLOPT_LEDGER"], "a", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write(json.dumps({"event": "end", "id": call, "cost": cost, "role": role}) + "\n")


def main():
    # SkillOpt already passes `--tools ""`. Refuse anything else, because this process is not sandboxed.
    args = sys.argv[1:]
    if "--tools" not in args or args[args.index("--tools") + 1] != "":
        print("refusing to start: optimizer calls must have no tools", file=sys.stderr)
        return REFUSED
    try:
        call = reserve()
    except SpendingCap as e:
        print(e, file=sys.stderr)
        return REFUSED
    limit = os.environ.get("SKILLOPT_CALL_CAP_USD", "1.00")
    # No user settings, hooks or MCP servers either.
    cmd = ["claude", "--max-budget-usd", limit, "--setting-sources", "project", "--strict-mcp-config", *args]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    settle(call, reported_cost(proc.stdout), "optimizer")
    sys.stdout.write(proc.stdout)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())

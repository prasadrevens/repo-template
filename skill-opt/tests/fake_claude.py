#!/usr/bin/env python3
"""Stand-in for `claude`, for testing the plumbing. Its scores mean nothing.

As the agent, it writes `good` only when the installed skill contains MAGIC-RULE.
As the optimizer, it proposes adding MAGIC-RULE.
"""
import json
import pathlib
import sys

args = sys.argv[1:]
sys.stdin.read()
if "stream-json" in args:
    skills = list(pathlib.Path(".claude/skills").glob("*-agent/SKILL.md"))
    good = any("MAGIC-RULE" in s.read_text() for s in skills)
    pathlib.Path("answer.txt").write_text("good" if good else "bad")
    call = {"type": "tool_use", "id": "t1", "name": "Write", "input": {"file_path": "answer.txt"}}
    print(json.dumps({"type": "assistant", "message": {"content": [call]}}))
    print(json.dumps({"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": "t1", "content": "written"}]}}))
    text = "Done."
else:
    text = json.dumps({
        "batch_size": 2, "failure_summary": [], "reasoning": "test", "selected_indices": [0],
        "patch": {"reasoning": "test", "edits": [{"op": "append", "content": "MAGIC-RULE: write good."}]},
        "edits": [{"op": "append", "content": "MAGIC-RULE: write good."}]})
print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": text,
                  "total_cost_usd": 0.01, "num_turns": 2, "usage": {"input_tokens": 1, "output_tokens": 1}}))

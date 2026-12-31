#!/usr/bin/env python3
"""Stand-in for `claude`, for testing the plumbing. Its scores mean nothing.

As the agent on a security task, it asks for approval first, then writes a valid
findings file only when the installed skill contains MAGIC-RULE. As the optimizer, it
proposes adding MAGIC-RULE.
"""
import json
import os
import pathlib
import sys

OVER_BUDGET = False  # a test turns this on in its own copy
args = sys.argv[1:]
if "--version" in args:
    sys.exit(print("0.0.0 (fake)"))
sys.stdin.read()
if "--tools" not in args:
    text = "Shall I start?"
    events = [{"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}]
    if "--resume" in args:
        good = "MAGIC-RULE" in pathlib.Path(".claude/skills/security-agent/SKILL.md").read_text()
        findings = [{"file": "README.md", "line": 1, "severity": "low", "title": "x"}] if good else []
        pathlib.Path("findings.json").write_text(json.dumps(findings))
        call = {"type": "tool_use", "id": "t1", "name": "Write", "input": {"file_path": "findings.json"}}
        result = {"type": "tool_result", "tool_use_id": "t1", "content": "written"}
        events = [{"type": "assistant", "message": {"content": [call]}},
                  {"type": "user", "message": {"content": [result]}}]
        text = "Done."
    if OVER_BUDGET:
        print(json.dumps({"type": "result", "subtype": "error_max_budget_usd", "is_error": True, "session_id": "s1",
                          "total_cost_usd": 2.05, "num_turns": 9, "usage": {}}))
        sys.exit(1)
    log = pathlib.Path(os.environ["CLAUDE_CONFIG_DIR"], "projects", "ws", "s1.jsonl")
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a") as out:
        out.writelines(json.dumps(e) + "\n" for e in events)
else:
    text = json.dumps({
        "batch_size": 2, "failure_summary": [], "reasoning": "test", "selected_indices": [0],
        "patch": {"reasoning": "test", "edits": [{"op": "append", "content": "MAGIC-RULE: look hard."}]},
        "edits": [{"op": "append", "content": "MAGIC-RULE: look hard."}]})
print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": text, "session_id": "s1",
                  "total_cost_usd": 0.01, "num_turns": 2, "usage": {"input_tokens": 1, "output_tokens": 1}}))

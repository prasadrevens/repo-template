#!/usr/bin/env python3
"""Roster drift check — asserts the skill pack and _shared/ROSTER.md agree.

Run from anywhere:  python _shared/tools/roster_check.py
Exit 0 = in sync; exit 1 = drift (prints exactly what to fix). No third-party deps.

Invariants enforced:
  1. Every skills/<x>/ folder (with a SKILL.md) has a row in ROSTER.md.
  2. Every ROSTER.md row points at a real skills/<x>/SKILL.md (no dangling entries).
  3. The orchestrator still defers to the roster (coding-agent/SKILL.md references ROSTER.md).
  4. Every skill marked `specialist` is actually named somewhere under coding-agent/ (i.e. wired
     into a pipeline stage) — this is the check that would have caught qa-agent being unwired.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parents[2]  # _shared/tools/ -> _shared -> skills/
ROSTER = SKILLS_DIR / "_shared" / "ROSTER.md"
ORCHESTRATOR = "coding-agent"

# A roster row: | `skill-name` | kind | ... | ... |
ROW = re.compile(r"^\|\s*`([a-z0-9][a-z0-9-]*)`\s*\|\s*([a-z-]+)\s*\|")


def skill_folders() -> set[str]:
    """Real skills = a directory holding a SKILL.md, excluding _shared and dotfolders."""
    return {
        d.name
        for d in SKILLS_DIR.iterdir()
        if d.is_dir()
        and not d.name.startswith((".", "_"))
        and (d / "SKILL.md").is_file()
    }


def roster_rows() -> dict[str, str]:
    """Parse ROSTER.md's table -> {skill_name: kind}."""
    rows: dict[str, str] = {}
    for line in ROSTER.read_text().splitlines():
        m = ROW.match(line)
        if m:
            rows[m.group(1)] = m.group(2)
    return rows


def orchestrator_text() -> str:
    """All markdown under coding-agent/, concatenated — what the orchestrator 'knows'."""
    root = SKILLS_DIR / ORCHESTRATOR
    return "".join(p.read_text() for p in root.rglob("*.md")) if root.is_dir() else ""


def main() -> int:
    if not ROSTER.is_file():
        print(f"FAIL: roster not found at {ROSTER}")
        return 1

    folders = skill_folders()
    rows = roster_rows()
    roster_names = set(rows)
    errors: list[str] = []

    # 1. every folder is registered
    for name in sorted(folders - roster_names):
        errors.append(f"skills/{name}/ exists but has NO row in ROSTER.md — add one")

    # 2. no dangling roster entries
    for name in sorted(roster_names - folders):
        errors.append(f"ROSTER.md lists `{name}` but skills/{name}/SKILL.md is missing — remove the row or restore the skill")

    # 3. the orchestrator defers to the roster
    orch_skill = SKILLS_DIR / ORCHESTRATOR / "SKILL.md"
    if orch_skill.is_file() and "ROSTER.md" not in orch_skill.read_text():
        errors.append(f"{ORCHESTRATOR}/SKILL.md no longer references ROSTER.md — the invocation map must defer to the roster")

    # 4. every specialist is wired into the orchestrator
    orch = orchestrator_text()
    for name, kind in sorted(rows.items()):
        if kind == "specialist" and name not in orch:
            errors.append(f"`{name}` is a specialist but is never named under {ORCHESTRATOR}/ — wire it into a pipeline stage")

    if errors:
        print(f"ROSTER DRIFT — {len(errors)} issue(s):")
        for e in errors:
            print(f"  • {e}")
        print(f"\nFix ROSTER.md + {ORCHESTRATOR}, then re-run: python _shared/tools/roster_check.py")
        return 1

    print(f"roster OK — {len(folders)} skills registered and wired: {', '.join(sorted(folders))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# Skill inventory and pilot set

Checked 2026-12-31 against the skills in `repo-template-main (1).zip`, unpacked unchanged at the repo root.
"Verified" means I ran the script, resolved the path, or read the current docs. "Judgement" means it is a guess the tests should settle.

## The nine skills

Words = every `.md` file in the skill folder.

| Skill | SKILL.md lines | Words | Shape | Pilot |
|---|---|---|---|---|
| coding-agent | 86 | 2,884 | Orchestrator, 7 stages, 3 stops | **Yes** |
| qa-agent | 337 | 13,603 | Pipeline, 7 references, 4 scripts | **Yes** |
| security-agent | 61 | 2,055 | Short router + knowledge files | **Yes** |
| backend-agent | 72 | 1,551 | Short router + knowledge files | |
| frontend-agent | 70 | 1,634 | Short router + knowledge files | |
| design-agent | 75 | 1,682 | Short router + knowledge files | |
| system-design-agent | 63 | 1,784 | Short router + knowledge files | |
| context-agent | 83 | 1,814 | Router + graph format + checker | |
| documentation-agent | 63 | 1,330 | Router + document specs | |

## What looks outdated

### Whole pack, verified
1. **`recommended_model` does nothing.** Eight skills use it. It is not a Claude Code field; the supported ones are `model` and `effort` ([docs](https://code.claude.com/docs/en/skills)).
2. **Wrong file name.** The skills read and write `AGENT.md`. The template ships `AGENTS.md`, which is the name Claude Code loads when there is no `CLAUDE.md` ([docs](https://code.claude.com/docs/en/memory)). An `AGENT.md` made by documentation-agent would not be loaded automatically.
3. **Script paths depend on the working directory.** `python scripts/...`, `python tools/graph_check.py` and `_shared/...` do not resolve from a project root. `${CLAUDE_SKILL_DIR}` exists for this.

### Per skill, verified
- **qa-agent:** `test_inventory.py` and `detect_test_stack.py` match layer names as substrings, so `test_upload.py` counts as a *load* test and the unit layer is reported missing. CI templates pin `actions/checkout@v4`; the latest major is v7.
- **context-agent:** the docstring of `graph_check.py` says it reports stale pages; it only prints a reminder.
- **backend-agent:** promises repository and worker templates; only handler and migration exist.
- **frontend-agent:** defaults to Next.js 15; npm's current release is 16.5.3.

### Judgement, for the tests to settle
- **coding-agent** says it applies to *every* implementation task, then requires three stops, a context graph, summaries and a final report. This may stall or bloat small fixes. The stops exist so the user can switch from Opus to Sonnet.
- **qa-agent** is about seven times the size of the others. Much of it is general testing knowledge Opus 5.6 may already have.
- **Generic knowledge files** (OWASP lists, REST rules, SOLID) may add cost without changing results. Anthropic's advice for Claude 5 models is lightweight skills that hold your own opinions, without over-constraining ([post](https://claude.com/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models)).

## Why these three
They cover the pack's three shapes: orchestrator, large pipeline with scripts, and short router (six of nine skills). Their output can also be scored by code instead of opinion. Design, system design and documentation need a judge, so they are a poor first pilot. Findings on security-agent are a hint, not proof, for the other five routers.

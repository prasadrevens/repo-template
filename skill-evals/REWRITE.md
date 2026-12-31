# Hand rewrite for Opus 5.6

Base: `d8ab13c`. All nine `SKILL.md` files, `coding-agent/knowledge/pipeline.md` and parts of
`_shared/CONVENTIONS.md`. Knowledge files, templates and scripts are otherwise unchanged. No
shared test task was read while writing this. Not scored yet.

Sources: [prompting Opus 5.6](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6),
[skill best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices),
[context engineering for Claude 5](https://claude.com/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models).

## Behavior that changes
- **coding-agent** picks a light, standard or full path. Before, every change took the seven stages.
  Stage numbers, the three stops and `.agent/` files are the same on the full path. It pauses
  between phases only if the user asked to approve each one.
- **qa-agent** skips state files and strategy for scoped requests, and may fix product code when the
  user asked for a fix. It reuses a passing result if nothing changed since.
- **security-agent** reports every finding and labels unconfirmed ones, and checks for a control
  elsewhere before calling one missing.
- **Agent file:** skills use whichever of `AGENTS.md`, `AGENT.md` or `CLAUDE.md` exists and create
  `AGENTS.md` if none does.
- **Descriptions** say what the skill does, when to use it, and which neighbor to use instead.
- `recommended_model` is gone; `_shared/CONVENTIONS.md` section 3 keeps the model table.

## Known and left alone
- `test_inventory.py` and `detect_test_stack.py` mislabel some tests; qa-agent now treats their
  output as leads.
- `graph_check.py` doesn't check staleness, `index.md` or `MOC/`; context-agent now says so.

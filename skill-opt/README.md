# SkillOpt for this skill pack

Runs [SkillOpt](https://github.com/microsoft/SkillOpt) on one `SKILL.md` at a time. It tries the skill on training
tasks, has a second model propose a few edits, and keeps an edit only if the validation score rises.

## Setup

The PyPI release (0.2.0) cannot use Claude Code as the optimizer, so install the pinned commit:

```bash
pip install pytest "skillopt @ git+https://github.com/microsoft/SkillOpt@db2f42741334c0c045e46323be31c9e877d72722"
python -m pytest skill-opt/tests      # uses a fake `claude`, costs nothing
```

A real run needs a `claude` command that is signed in, or `ANTHROPIC_API_KEY`. No OpenAI or Azure key is needed.
The agent gets the Bash tool without prompts, so run this in a container or a sandbox, not in a folder you care about.

## Run

```bash
python skill-opt/train.py    --skill qa-agent --tasks <dir> --out runs/qa --cap-usd 15
python skill-opt/evaluate.py --skill qa-agent --tasks <dir> --optimized runs/qa/SKILL.md --out runs/qa-test --cap-usd 15
```

`train.py` never loads the test tasks. `evaluate.py` compares no skill, the current skill and the optimized skill.
Neither edits `.claude/skills/`.

## What to know

- **Spending:** `claude_metered.py` wraps every call, optimizer included, and refuses a call that could pass the cap.
- **Scope:** only the body of `SKILL.md` is trained. Frontmatter and the skill's other files stay as they are.
- **Noise:** validation runs each task 3 times and the test runs each 5 times, because a single lucky run can pass the
  gate. [A later study](https://arxiv.org/pdf/2610.37201) found most validation gains were no larger than chance.
- **Ceiling:** if the current skill already gets full marks on validation, no edit can be accepted.
- **Failures:** an agent that could not run (not signed in, timeout) stops the run. It is never scored as 0.

## Expected cost

For 2 training, 2 validation and 2 test tasks per skill, with the defaults:

| | Agent runs | Optimizer calls | Low | Middle | High |
|---|---|---|---|---|---|
| Training | 30 | about 12 | $5 | $12 | $28 |
| Final test, 3 versions | 30 | 0 | $5 | $11 | $24 |

These are guesses, not measurements. They assume $0.15, $0.35 or $0.80 per agent run at Opus 5.6 API prices ($4 input,
$20 output, $0.20 cache read per million tokens). Measure one run before setting a cap.

## Task format

Provisional until the shared tests land; only `load_tasks`, `prepare` and `grade` in `adapter.py` depend on it.

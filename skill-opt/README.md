# SkillOpt for this skill pack

Runs [SkillOpt](https://github.com/microsoft/SkillOpt) on one `SKILL.md` at a time. It tries the skill on training
tasks, has a second model propose a few edits, and keeps an edit only if the validation score rises.

## Setup

The PyPI release (0.2.0) cannot use Claude Code as the optimizer, so install the pinned commit:

```bash
pip install pytest "skillopt @ git+https://github.com/microsoft/SkillOpt@db2f42741334c0c045e46323be31c9e877d72722"
python -m pytest skill-opt/tests      # uses a fake `claude`, costs nothing
```

Then do the one-time setup in `skill-evals/README.md` (sandbox runtime and `CLAUDE_CODE_OAUTH_TOKEN` or
`ANTHROPIC_API_KEY`). The tests need the sandbox runtime too. No OpenAI or Azure key is needed.

## Run

```bash
python skill-opt/train.py --skill qa-agent --out runs/qa --cap-usd 15
```

This learns from the training and validation tasks in `skill-evals/` and writes a full skills folder to
`runs/qa/optimized-pack`. It never edits `.claude/skills/`. The final comparison uses the shared scorer, so every
method is judged the same way. Use the same `--max-usd` for every arm:

```bash
python skill-evals/evalkit.py run qa-agent/test --arm skillopt --skills runs/qa/optimized-pack --trial 1 --max-usd 2
```

## What to know

- **Isolation:** agent runs and scoring go through `skill-evals/evalkit.py`, which locks both in a sandbox. SkillOpt's
  optimizer calls run outside it, so `claude_metered.py` refuses to start one unless all tools are off.
- **Spending:** `--call-cap-usd` (default $2) limits each agent run and optimizer call. No call starts if it could pass
  `--cap-usd`. Claude Code can go slightly over a limit, so leave some headroom.
- **Lost runs:** a run that hits its limit is paid for but not scored. `train.py` prints how many there were. If every
  repeat of a task is lost, it stops.
- **Scope:** only the body of `SKILL.md` is trained. Frontmatter and the skill's other files stay as they are.
- **Final test:** `train.py` refuses to start if the held-out tasks are switched on.
- **Noise:** validation runs each task 3 times, because a single lucky run can pass the gate. [A later study](https://arxiv.org/pdf/2610.37201) found most validation gains were no larger than chance.
- **Ceiling:** if the current skill already gets full marks on validation, no edit can be accepted.
- **Failures:** an agent that could not run (not signed in, timeout) stops the run. It is never scored as 0.

## Expected cost

Per skill, with 2 training and 2 validation tasks and the defaults: 30 agent runs and about 12 optimizer calls. That is
roughly $12, with a range of $5 to $28. The final test adds $0.15 to $0.80 per run, for each arm, task and trial.

These are guesses, not measurements. They assume $0.15, $0.35 or $0.80 per agent run at Opus 5.6 API prices ($4 input,
$20 output, $0.20 cache read per million tokens). Measure one run before setting a cap.

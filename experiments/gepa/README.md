# GEPA on SKILL.md files

GEPA runs a skill on training tasks, shows the failures to a model, and asks it for a better
version. It keeps versions that score higher. This runner applies it to the body of one skill.

## Safeguards

[A 2026 study](https://arxiv.org/pdf/2610.37201) found that GEPA's validation gains mostly
disappeared on unseen tasks. So this runner:

- re-scores the winner and the original on validation, and keeps the original unless the win repeats
- never loads the final test tasks while optimizing (`test` is a separate command)
- limits the new body to 1.1 times the original length
- leaves the frontmatter alone, because changing it changes when the skill triggers
- runs test agents only through the shared scorer, which locks them in a sandbox, and stops if that lock is refused
- makes its own rewriting calls to Claude with no tools, so they return text and can't run commands
- retries a crashed run once and then stops, instead of scoring it 0
- stops at a dollar limit (`--max-usd`; calls already running can overshoot it)

## Run

    uv venv && uv pip install -r requirements.txt pytest
    pytest tests          # free: uses a fake scorer and a fake model

    python optimize_skill.py optimize --skill ../../.claude/skills/security-agent \
      --out runs/security-agent --max-usd 20
    SKILL_EVAL_HELDOUT=<tasks folder> python optimize_skill.py test \
      --skill ../../.claude/skills/security-agent --out runs/security-agent --max-usd 20 \
      --baseline ../../skill-evals/results/baseline.jsonl

Tasks and scores come from `skill-evals/evalkit.py`. The defaults (22 evaluations, 2 tasks per
rewrite) fit 2 training and 2 validation tasks.

## Credentials

Only Claude is needed. Set `CLAUDE_CODE_OAUTH_TOKEN` (from `claude setup-token`, uses the plan's
limits) or `ANTHROPIC_API_KEY` (billed per token). The scorer and the rewriting step both read it.
Set up the sandbox first: see `skill-evals/README.md`. GEPA's own `gskill` pipeline was not used: it needs Docker and
SWE-smith bug-fixing tasks, which do not match these skills.

## Cost estimate (not measured)

Prices for Opus 5.6: $4 input, $20 output, $0.20 cache read per million tokens. Assumed task run:
about 15 turns, 40K new input tokens, 450K cached, 10K output, so roughly $0.50 (range $0.25 to
$1). A rewrite is about $0.20.

| Per skill | 2 train / 2 val / 2 test | 4 train / 4 val / 8 test |
|---|---|---|
| Optimize (4 rewrites, 2 reach validation) | 22 runs | 28 runs |
| Confirm on validation (2 repeats) | 8 runs | 16 runs |
| Final test (4 versions, 3 repeats) | 24 runs | 96 runs |
| **Total** | 54 runs, about $28 ($14 to $55) | 140 runs, about $71 ($36 to $141) |

The four versions are no skill, current, placebo (current again, to show noise) and GEPA.
`--baseline` reuses the first three when model, effort, Claude version, skills and trial count
match. That leaves 36 runs (about $19) or 68 runs (about $35) per skill.
Replace this table with measured costs after the first run.

## Status

The runner passes its plumbing tests and reads the shared tasks. No skill has been optimized and
no model has been called.

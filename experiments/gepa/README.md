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
- stops on a crash instead of scoring it 0, and stops at a dollar limit (`--max-usd`; calls
  already running can overshoot it)

## Run

    uv venv && uv pip install -r requirements.txt pytest
    pytest tests          # free: uses a fake scorer and a fake model

    python optimize_skill.py optimize --skill ../../.claude/skills/security-agent \
      --tasks tasks.jsonl --scorer "<command>" --out runs/security-agent --max-usd 15 \
      --max-evals 22 --minibatch 2
    python optimize_skill.py test     (same --skill, --tasks, --scorer, --out) --max-usd 15

The task and scorer formats are at the top of `optimize_skill.py`.

## Credentials

Only Claude is needed. The rewriting step calls `claude -p`, so it needs either a signed-in
Claude Code (uses the plan's limits) or `ANTHROPIC_API_KEY` (billed per token). The scorer needs
whatever the shared tests use. GEPA's own `gskill` pipeline was not used: it needs Docker and
SWE-smith bug-fixing tasks, which do not match these skills.

## Cost estimate (not measured)

Prices for Opus 5.6: $4 input, $20 output, $0.20 cache read per million tokens. Assumed task run:
about 15 turns, 40K new input tokens, 450K cached, 10K output, so roughly $0.50 (range $0.25 to
$1). A rewrite is about $0.20.

| Per skill | 2 train / 2 val / 2 test | 4 train / 4 val / 8 test |
|---|---|---|
| Optimize (4 rewrites, 2 reach validation) | 22 runs | 28 runs |
| Confirm on validation (2 repeats) | 8 runs | 16 runs |
| Final test (3 versions, 3 repeats) | 18 runs | 72 runs |
| **Total** | 48 runs, about $25 ($13 to $49) | 116 runs, about $59 ($30 to $117) |

Reusing the baseline's final test scores for "no skill" and "current skill" would cut the final
test runs by two thirds. Replace this table with measured costs after the first run.

## Status

The runner passes its plumbing tests. No skill has been optimized and no model has been called.

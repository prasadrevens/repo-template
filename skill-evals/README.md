# Shared skill tests

18 tasks for the three pilot skills, scored by code. Each skill has 2 training, 2 validation and 2 final test tasks.
A score is the weighted share of checks passed, from 0 to 1. `INVENTORY.md` explains the choice of skills.

| Kind | What the agent does | How it is scored |
|---|---|---|
| coding-agent | Changes a small repo | Hidden behaviour checks. Some rules are only in the repo's docs |
| qa-agent | Writes tests, and fixes bugs in most tasks | Its tests must pass on correct code and fail on 9 to 12 deliberately broken versions |
| security-agent | Writes `findings.json` | Planted flaws found and rated, minus false alarms on safe code that looks risky |

## Use

```bash
python3 evalkit.py list
python3 evalkit.py selftest [TASK]     # untouched repo must score 0.5 or less, reference answer 1.0

# One command, where `claude` is signed in. The last line is {"score", "feedback", "cost_usd"}.
# Exit code 2 means the run itself failed. Don't count it as 0.
python3 evalkit.py score code-page-fix --skills ../.claude/skills
python3 evalkit.py score code-page-fix --no-skill

# Named runs, for the comparison table
python3 evalkit.py run qa-agent/val --arm current --skills ../.claude/skills --trial 1
python3 evalkit.py report

# Any other way of running the agent: prepare, let it work, grade
python3 evalkit.py prepare sec-uploads --arm current --skills ../.claude/skills   # prints a folder
#   give the agent prompt.txt, with workspace/ as its working folder
python3 evalkit.py grade <folder>
```

`--skills` takes the whole skills folder, `_shared/` included. Runs go to `$SKILL_EVAL_RUNS`, or the temp folder.

## Rules for a fair comparison
1. **Learn from training and validation only.** Final test tasks are not on this branch. They are in the project files under
   `skill-eval-heldout/`. Don't open them. `heldout.sha256` shows whether they have changed. Set `SKILL_EVAL_HELDOUT` to
   their `tasks` folder for the final comparison only.
2. **Same model, effort, tools and number of trials for every arm.** Use a fresh session for each run.
3. **Include `no-skill`, `current` and `placebo`.** Placebo is an unchanged copy of `current`. The gap between those two is noise.
4. **Keep the agent out of this folder.** Workspaces are made outside the repo.

## Details that affect scores
- The prompt names the skill, so this does not test whether a skill triggers by itself.
- If the agent stops for approval before changing anything, the runner says "Looks good, continue." up to 3 times and
  records it as `nudges`. With `prepare` and `grade` you have to do this yourself.
- Files in `.agent/`, `.context/`, `.qa/` and `.claude/` are neither needed nor penalised.
- Security findings are matched by file, line range and keywords. Read a surprising miss by hand before trusting it.
- With 2 tasks per split, this is a trial of the process. Only large differences mean anything.

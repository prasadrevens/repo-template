# Shared skill tests

18 tasks for the three pilot skills, scored by code. Each skill has 2 training, 2 validation and 2 final test tasks.
A score is the weighted share of checks passed, from 0 to 1. `INVENTORY.md` explains the choice of skills.

| Kind | What the agent does | How it is scored |
|---|---|---|
| coding-agent | Changes a small repo | Hidden behaviour checks. Some rules are only in the repo's docs |
| qa-agent | Writes tests, and fixes bugs in most tasks | Its tests must pass on correct code and fail on 9 to 12 deliberately broken versions |
| security-agent | Writes `findings.json` | Planted flaws found and rated, minus false alarms on safe code that looks risky |

## Set up once

```bash
npm install --prefix skill-evals --no-save @anthropic-ai/sandbox-runtime@0.0.84   # from the repo root
python3 -m pip install pytest
claude setup-token                      # opens the browser, prints a one-year token for your plan
export CLAUDE_CODE_OAUTH_TOKEN=...      # only in the terminal that runs the tests. ANTHROPIC_API_KEY also works
```

Linux also needs `bubblewrap`, `socat` and `ripgrep`. macOS needs nothing else.

## Use

```bash
python3 evalkit.py list
python3 evalkit.py selftest [TASK]     # untouched repo must score 0.5 or less, reference answer 1.0

# One command, where `claude` is signed in. The last line is {"score", "feedback", "cost_usd"}.
# Exit code 2 means the run itself failed, 3 that the lock is not tight, and 4 that it
# reached --max-usd. Don't count any of them as 0.
python3 evalkit.py score code-page-fix --skills ../.claude/skills
python3 evalkit.py score code-page-fix --no-skill

# Named runs, for the comparison table
python3 evalkit.py run qa-agent/val --arm current --skills ../.claude/skills --trial 1
python3 evalkit.py report
python3 evalkit.py export --arm current --arm placebo      # writes results/baseline.jsonl for other threads

# Any other way of running the agent: prepare, let it work, grade
python3 evalkit.py prepare sec-uploads --arm current --skills ../.claude/skills   # prints a folder
#   give the agent prompt.txt, with workspace/ as its working folder
python3 evalkit.py grade <folder>
```

`--skills` takes the whole skills folder, `_shared/` included. Runs go to `$SKILL_EVAL_RUNS`, or the temp folder.

`--max-usd 2` on `run` or `score` stops a single run at about that cost. Claude Code checks between steps, so it can go slightly over.
A stopped run is not scored, but its cost is printed. Use the same limit for every arm and report how many runs each arm lost to it.
On a Claude plan, the dollar amounts are estimates at API prices.

`export` writes one JSON line per run: `skill`, `split`, `task`, `arm`, `trial`, `score`, `model`, `effort`, `nudges`,
`claude_version`, `skills_sha256` and `usage`. Reuse a score only if model, effort, version and skill hash match yours. Final test rows
have no feedback text.

## The lock

`run` and `score` start Claude inside Anthropic's sandbox runtime (`isolate.py`). It wraps the whole process, because Claude Code's own
Bash sandbox covers shell commands only and [is not a security boundary](https://code.claude.com/docs/en/sandboxing). Scoring is locked
in the same way, since it runs code the agent wrote. Before each run a check tries to break out with that run's exact
settings. If anything gets through, or the runtime is missing, it stops with exit code 3. There is no switch to skip this.

| Blocked | Not blocked |
|---|---|
| Reading home folders, other disks, temp folders and these graders | Reading system files and installed programs, such as `/usr`, `/opt`, `/Applications` |
| Writing anywhere except the run's own folder | Filling the disk or using a lot of CPU |
| Every internet host except `api.anthropic.com` | Sending what it can read to Claude, as any session does |
| Your exported variables, and the real token: the agent sees a stand-in | Using up your plan's limits |
| On macOS: listing the Keychain, controlling other apps | A flaw in the sandbox itself. It is a research preview |

The check puts a small marker file named `.skill-eval-canary-...` in the home, temp and test folders, and removes it afterwards.
Tested on Linux. **Not yet run on macOS**: if the rules differ there, the check should refuse, not run unlocked.
`prepare` does not lock anything, so an agent you start by hand has whatever access you give it.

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

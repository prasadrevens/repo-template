# Trimmed skills: what was cut and what to retire

Status 2026-12-31: **drafts, not yet scored.** Nothing here shows that the trimmed skills work as
well as the originals. The originals are at commit `d8ab13c`.

## Rule for cutting
Keep a line if it is a house rule, a choice between valid options, a file name or format other
steps depend on, or a guard against a known failure. Cut it if it is general engineering knowledge,
repeats another file, or no longer works.

## Size
Words in every `.md` file of the skill.

| Skill | Before | After | Cut |
|---|---|---|---|
| coding-agent (pilot) | 3,016 | 483 | 84% |
| qa-agent (pilot) | 13,917 | 407 | 97% |
| security-agent (pilot) | 2,135 | 321 | 85% |
| backend-agent | 1,595 | 254 | 84% |
| frontend-agent | 1,681 | 273 | 84% |
| design-agent | 1,726 | 316 | 82% |
| system-design-agent | 1,896 | 268 | 86% |
| context-agent | 1,867 | 266 | 86% |
| documentation-agent | 1,383 | 217 | 84% |
| **Total** | **29,216** | **2,805** | **90%** |

The nine descriptions, which load in every session, went from 7,941 to about 2,200 characters.
Knowledge files load only on demand, so the saving in a real run is smaller than 90%. Token use in
the shared tests will show it.

## What was cut
- **coding-agent:** the pipeline was written out in three files, and again in `workflow.md`. One
  copy is left. Stage numbers, the three stops, `.agent/PROGRESS.md` and the report fields are
  unchanged because `workflow.md` prompts refer to them. The description no longer claims every
  task. The per-stage summary files are gone.
- **qa-agent:** all seven references, the CI templates, the `.qa/state.json` tracking (a second
  progress system beside `.agent/`) and the two detection scripts, which misclassify tests (see
  `INVENTORY.md`). `smoke_check.py` and `load_test.py` stay, and both ran correctly on a local server.
- **security-agent:** the OWASP, Kubernetes, Terraform and privacy checklists. The evidence rules,
  report format and the list of what scanners miss stay.
- **Other six:** textbook content (design patterns, REST rules, type scales, Core Web Vitals,
  teaching mode) and the self-review files that repeat the rules.

## Changes that are not cuts
These could affect scores separately from length:
- `AGENT.md` became `AGENTS.md`, the name the template ships and Claude Code reads. The old
  documentation-agent could also create a `CLAUDE.md` pointing at `AGENT.md`, and by default
  a `CLAUDE.md` stops Claude Code from reading `AGENTS.md`
  ([docs](https://code.claude.com/docs/en/memory)).
- Design output goes to `artifacts/design/`, as in `workflow.md`, not `docs/`.
- `recommended_model` is removed because Claude Code ignores it.
- Script paths use `${CLAUDE_SKILL_DIR}`.
- Much of the remaining text is condensed or reworded, not only deleted.

## Retire or merge: recommendations
None of these has been done. All nine skills are still here.

| Skill | Recommendation | Why | What would change my mind |
|---|---|---|---|
| backend-agent | Retire, and move its rules to `AGENTS.md` or a path-scoped rule | Mostly standard practice for Opus 5.6. Its house choices fit in a few lines | It beats no skill on backend tasks |
| context-agent and documentation-agent | Merge into one | Both survey the repo, stamp freshness and call each other | They are used apart in practice |
| system-design-agent | Keep, trimmed | Right-sizing and decision-record rules are real preferences | No gain over no skill |
| design-agent | Keep, trimmed | The list of banned AI-looking defaults is your taste, which a model can't infer | |
| frontend-agent | Keep, trimmed | "Purpose picks the architecture" guards against a specific past failure | No gain over no skill |
| coding-agent, qa-agent, security-agent | Decide from the pilot scores | | |

Merging or retiring also means editing `workflow.md`, `README.md` and `_shared/ROSTER.md`.
`workflow.md` names context-agent 18 times.

## Bugs found on the way
- `graph_check.py` reads only `pages/`. In a small test it missed a broken link in a `MOC/` file and
  reported a page linked from `index.md` as an orphan. It is unchanged here, and the trimmed skill
  says to check those by hand.
- `workflow.md` still says `AGENT.md` in several prompts.

## Most likely to hurt
If a trimmed skill scores lower, restore these first:
1. qa-agent: language-specific test patterns and the CI templates.
2. security-agent: the code-audit checklist.
3. coding-agent: the per-phase done gate, especially the search for TODOs and stubs.

## Evidence on length
SkillsBench ([paper](https://arxiv.org/pdf/2602.12670)) found gains of 19.0 and 21.5 points for its
two shorter groups and 0.7 for the longest, but the longest group had only 5 tasks. Tasks with four
or more skills gained 10.1 points, against 18 to 19 for one to three. Software engineering gained
11.6, among the smallest of its domains. None of this was measured on these skills or Opus 5.6.

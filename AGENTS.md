# AGENTS.md

Guidance for AI coding agents working in this repository.

## Repository

`dev-repo-template` — base template for new development repositories. It carries the agent skill
pack and the delivery workflow; the project built from it carries the product code.

**Set this section to the real project when you clone the template.** The skills in
`.claude/skills/` are deliberately generic and read project specifics from this file and the
`.context/` graph at runtime — that is what keeps them portable. Project facts belong here, never
inside a skill.

## Layout

| Path | Role |
|---|---|
| `workflow.md` | The delivery workflow (human-led). Phases, prompts, gates. |
| `.claude/skills/` | The skill pack — `coding-agent` orchestrates, specialists execute. |
| `inbox_00/` | Landing zone for raw client input. **Gitignored.** |
| `artifacts/` | Committed outputs: `intake/`, `product/`, `design/`, `epics/`. |
| `submodules/` | Service and sub-repos, integrated as git submodules. |
| `.context/` | Linked knowledge graph (`context-agent` owns it). |
| `.agent/` | Pipeline progress and stage summaries. **Gitignored.** |

Work flows one way: `inbox_00/` → `artifacts/intake/` → `artifacts/product/` →
`artifacts/design/` → `artifacts/epics/` → code. Read the relevant artifact before writing code;
don't re-derive decisions that are already recorded.

## Submodules

Service repos live under `submodules/` and are integrated as **git submodules**. The root repo
pins each service to an exact commit, so one root commit reproduces one working combination of
services. A submodule is a *pointer*, not a copy — the root sees nothing you do inside a service
until the pointer is committed.

- **Know which repo you are in before every commit.** Running `git commit` in the root when you
  meant the service (or the reverse) is the most common failure here. Check with
  `git rev-parse --show-toplevel`.
- **Land on a branch first.** A fresh submodule checkout is on a detached HEAD; commits made
  there are unreachable. `git checkout main` inside the submodule before working.
- **Commit and push inside the service, then bump the pointer in the root.** In that order. A
  pointer bumped to an unpushed commit clones as a broken repo for everyone else.
- **Never stage a submodule pointer to silence a status line.** If the root reports
  `modified (new commits)` or `modified (untracked content)`, resolve it deliberately.
- **Cross-repo changes are ordered, not simultaneous:** provider first, consumer second, pointer
  bumps last. Write the order into the story before starting.
- **Never run a destructive git operation across the boundary.** `submodule update --force`,
  `reset --hard`, and `clean -fdx` can discard uncommitted work in a repo you weren't looking at.
  Stop and ask.
- **A submodule's own `AGENT.md` wins inside its tree.** Read it when working there.
- Services integrate through the contracts in `artifacts/design/` (`openapi.yaml`, event
  schemas) — not by reaching into each other's internals.

## Git conventions

- **Do not add agent signatures or co-author trailers to commits.** No
  `Co-Authored-By: Claude ...`, no `🤖 Generated with Claude Code` lines, and no
  similar attribution in commit messages or PR bodies.
- Write commit messages in the imperative mood, e.g. `Add build script`.
- Commit or push only when explicitly asked.
- Never commit directly to `main` when a feature branch is appropriate.

## Working agreements

- Keep changes scoped to what was asked; do not refactor unrelated code.
- Match the existing style, naming, and structure of surrounding files.
- Evidence over assertion: when reporting work done, name the file and paste the output of the
  command that proves it.
- Report partial work as partial. Never present an incomplete task as complete, and never
  silently reduce scope — declare it.

## Data handling

- Do not add secrets, credentials, or `.env` values to the repository.
- **Raw client material is never committed.** Briefs, spreadsheets, PDFs, and notes stage in
  `inbox_00/` (gitignored); only the redacted digest in `artifacts/intake/` ships.
- In committed artifacts, replace real client names, contacts, endpoints, and commercial figures
  with stable placeholders (`<Client>`, `<Partner>`, `<Contact-1>`). Git history is permanent.
- If you are unsure whether something should be redacted, flag it rather than guessing.

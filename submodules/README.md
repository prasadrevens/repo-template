# submodules

Every service and sub-repo that belongs to this project lives here, integrated as a **git
submodule**. The root repo is the umbrella: it holds the shared workflow, the artifacts, and the
agent skill pack, and it pins each service to an exact commit.

```
submodules/
  <service-a>/     → its own git repo, pinned to a commit by the root
  <service-b>/
  <shared-lib>/
```

## Why submodules

Each service keeps its own history, CI, release cycle, and ownership, while the root repo records
**one reproducible combination** of them. Checking out a root commit gives you the exact set of
service versions that worked together.

The tradeoff, and the source of nearly every problem below: a submodule is a *pointer*, not a
copy. The root tracks a commit SHA. Changes inside a service are invisible to the root until you
commit the pointer bump.

## Adding a service

```bash
git submodule add <repo-url> submodules/<service-name>
git commit -m "Add <service-name> submodule"
```

## Cloning the project

```bash
git clone --recurse-submodules <root-repo-url>

# already cloned without submodules:
git submodule update --init --recursive
```

## Working inside a service

A fresh submodule checkout is on a **detached HEAD**. Check out a branch before you touch
anything, or your commits will be unreachable.

```bash
cd submodules/<service-name>
git checkout main && git pull        # land on a branch first
# ... work, commit, push inside the service ...

cd ../..
git add submodules/<service-name>    # records the new pointer
git commit -m "Bump <service-name> to <short-sha>"
```

**Order matters and is not optional: commit and push inside the service first, then bump the
pointer in the root.** A pointer bumped to an unpushed commit clones as a broken repo for
everyone else.

## Useful commands

```bash
git submodule status                       # what commit each is pinned to
git submodule foreach 'git status -s'      # uncommitted work anywhere?
git submodule update --remote <name>       # move a pin to the remote branch tip
git diff --submodule                       # show pointer moves as commit ranges
```

## Rules

1. **Never commit a dirty pointer.** If `git status` in the root shows a submodule as
   `modified (untracked content)` or `modified (new commits)`, resolve it deliberately — either
   commit inside the service and bump, or discard. Don't `git add` it to make the message go away.
2. **Cross-cutting changes are ordered, not simultaneous.** A change spanning a service and the
   root (or two services) ships in dependency order: provider first, consumer second, pointer
   bumps last. Write the order down in the story before starting.
3. **Contracts cross the boundary; code does not.** Services integrate through the contracts
   under [../artifacts/](../artifacts/) (`design/openapi.yaml`, event schemas). Don't reach into
   another submodule's internals.
4. **The root owns the workflow, services own their code.** Product docs, design docs, epics, and
   the skill pack live in the root. Service-specific implementation detail lives in the service's
   own repo and its own `AGENT.md`.
5. **A service's own rules still apply.** Read the submodule's `AGENT.md`/`CLAUDE.md` when working
   inside it — its conventions win inside its own tree.

## For agents

See [../AGENTS.md](../AGENTS.md) for the full rules. The short version: know which repo you are
in before you commit, never stage a submodule pointer to make a status line disappear, and never
run a destructive git operation across the boundary — an interrupted `submodule update --force`
discards uncommitted work in a repo you may not have been looking at.

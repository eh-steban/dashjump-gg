# Worktree Workflow

Use a git worktree when running a parallel Claude Code agent on a separate branch -- for parallel feature development, hotfixes, or dependency migrations that need to land independently.

## When to Use It

| Scenario | Worktree? |
|----------|-----------|
| Parallel agent working on a separate feature | yes |
| Comparing two feature variants (A/B testing approaches) | yes |
| Hotfix needed on main while feature work is active | yes |
| Dependency migration that unblocks a feature branch | yes |
| Normal feature work, no conflicting active branch | no |
| Quick fix on the current branch | no |

## Creating a Worktree

```bash
# Creates ../dashjump-gg-<name>/ with isolated ports and a full stack
scripts/wt create <short-name> [branch-name]

# If branch-name is omitted, it is feat/<short-name>
scripts/wt create souls feature/souls-tracking
```

`scripts/wt` works from any checkout. The worktree branches from `main`, so each agent starts from a clean base. The script allocates ports, writes `.env`, copies the docker-compose override, and starts the stack. Then open a new terminal in the new directory and run `claude`.

## Viewing All Worktrees

```bash
scripts/wt list
# Shows: name, slot, ports (frontend/backend/parser/db), and Docker up/down status
```

## Starting the Stack

```bash
# Default: starts DB + backend + frontend only (~10s). No parser -- avoids 3+ min Rust compile.
scripts/wt start <name>

# Full stack including parser (needed for replay parsing workflows):
scripts/wt start <name> --full

# Apply migrations on first start:
scripts/wt exec <name> dashjump-backend alembic upgrade head
```

## Replay Files in Worktrees

Worktree parser containers share the main repo's replay cache via a bind mount defined in `docker-compose.override.yaml`:

```yaml
volumes:
  - ${MAIN_REPLAYS_DIR}:/parser/src/replays
```

`MAIN_REPLAYS_DIR` is written to the worktree's `.env` by `wt create` and points to `<repo-root>/parser/src/replays`. Any replay downloaded by the main stack is immediately available to all worktree parsers -- no copying needed. To use a replay in a probe or integration test, reference it by the path it has inside the container (`/parser/src/replays/<filename>`).

## Running Tests

After `scripts/wt start <name>`, run everything inside the worktree's own containers:

```bash
scripts/wt exec <name> dashjump-backend pytest
scripts/wt exec <name> dashjump-frontend npx vitest run --browser.headless
scripts/wt exec <name> dashjump-parser cargo test      # needs `start --full`

curl http://localhost:<PORT_BACKEND>/health            # ports: scripts/wt list
```

A plain `docker compose exec` in a worktree picks the wrong Compose file or ports. `scripts/wt exec` passes the right ones.

## Stopping

```bash
scripts/wt stop <name>    # docker compose down (keeps postgres-data volume)
```

## Port Assignment

The script assigns ports by lowest available slot (reuses freed slots):

| Slot | Frontend | Backend | Parser | DB   |
|------|----------|---------|--------|------|
| 1    | 3010     | 8010    | 9010   | 5442 |
| 2    | 3020     | 8020    | 9020   | 5452 |
| N    | 3000+N*10 | 8000+N*10 | 9000+N*10 | 5432+N*10 |

The `dashjump-gg-cargo-cache` volume is mounted in every parser, but cargo in the image writes to `/usr/local/cargo`, so the volume stays empty and each new parser container downloads and compiles everything again.

## private/ Submodule Branching

`private/` is a git submodule. Each worktree gets its own `private/` branch that mirrors the parent branch name. This keeps learnings and docs commits isolated per feature -- agents don't step on each other, and the knowledge added by a feature is visible as a clean diff when the branch merges.

`wt create` handles this automatically: it initializes the submodule and creates the matching branch. For existing worktrees that predate this behaviour, run manually:

```bash
git -C <worktree>/private checkout -b <branch-name>
```

When the feature PR merges to main, also merge the private branch:

```bash
git -C <worktree>/private push -u origin <branch>       # its commits exist nowhere else until pushed
git -C private fetch
git -C private checkout main
git -C private merge origin/<branch>
git -C private push
git add private
git commit -m "chore: update private submodule after <branch>"
```

`wt sync` rebases the private branch alongside the parent. `wt remove` stops, and removes nothing, while either tree has uncommitted work `private/` has commits or stashes that were never pushed, or a check cannot run. It does not look at ignored files: move any `.env` edits or replays you want to keep.

## Merge Workflow

When another worktree's branch is merged to `main`, bring your worktree up to date:

```bash
scripts/wt sync <name>
# Rebases the parent branch and private/ branch onto main,
# then runs alembic upgrade head against the worktree's DB.
# Each worktree has its own isolated postgres -- migrations don't auto-propagate.
```

Standard flow: agent commits + pushes -> PR merged to main -> run `wt sync` on other active worktrees.

## Removing a Worktree

```bash
scripts/wt remove <name>
# Runs docker compose down --volumes (removes namespaced postgres-data, not cargo cache)
# Removes the git worktree directory
# Deletes the branch (warns if unpushed commits)
```

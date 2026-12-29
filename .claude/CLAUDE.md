# dashjump.gg

Match analytics for Deadlock coaches. A Rust service parses replays, a FastAPI service transforms and stores them, and a React app shows them.

## Writing style

- Use `--` instead of em-dashes in prose, docs and commit messages.
- Never hard-wrap prose lines in Markdown. Let editors wrap.

## Everything runs in containers

Python, Node, Rust and their tools live in the service containers, not on the host. If a command is missing, run it in the container; never install it on the host.

```bash
docker compose up -d                                  # main checkout, from the repo root
docker compose exec dashjump-backend pytest           # `exec` enters the running container
docker compose exec dashjump-parser cargo test
docker compose exec dashjump-frontend npx vitest run --browser.headless

scripts/wt create <name> [branch]                     # a worktree beside the repo, with its own ports
scripts/wt start <name> [--full]                      # --full adds the parser, a slow first build
scripts/wt exec <name> dashjump-backend pytest         # the same `exec`, inside a worktree
scripts/wt list                                       # ports and state
```

Use `exec`, not `run`: `run` starts a fresh container. In a worktree always go through `scripts/wt`, which passes the Compose files, project directory and `.env` that a plain `docker compose` gets wrong. More in [worktrees.md](docs/infra/worktrees.md).

## Where things are

Shared agents and workflows read this table. They know nothing else about the project.

| What | Where |
|---|---|
| Rules | `.claude/rules/`, loaded by the paths each file names |
| Invariants, cited by id | `private/invariants.md` |
| Learnings | `private/learnings/`, through `scripts/learn` |
| Contracts between services | `private/specs/contracts/` |
| Replay reference | `private/specs/`, through the `replay-data` skill |
| Commit and branch rules | `~/.claude/docs/infra/git.md` |
| Developer agents | `backend-python`, `frontend-react`, `rust-parser` |
| Checks to run | the Commands section of `.claude/rules/<service>/index.md` |

`private/` is a submodule in a private repository; this repository is public. Never copy anything from `private/` into a tracked file here, a commit message or a pull request. In a worktree it has its own branch: commit there first, then the pointer here.

### Planning layout

`/plan-feature` and the `plan-loop` workflow read this section.

- **Specs:** `private/specs/<NN>-<name>.md`, with owner decisions beside it in `<NN>-<name>.decisions.md`. A change to shipped behavior gets `<NN>-<name>.delta-<change>.md`.
- **Plans:** `private/plans/{implementation,discovery,spikes,fixes}/`.
- **Templates:** `private/templates/plans/`.
- **Story guides:** `~/.claude/docs/user-story-breakdown/principles-hub.md`.
- **Invariants:** `private/invariants.md`.
- **Contracts:** `private/specs/contracts/`.
- **Strategy and experiments:** `private/product/`. An experiment is worth linking when one exists; it is not required.

Checkpoint lists in a plan are for the owner to run. Keep going past them unless the next step needs the answer.

## Learnings

A hook shows you earlier findings about a file when you open or change it with Read, Edit or Write. Reading through the shell shows nothing. `scripts/learn find <words>` searches the rest; do that before investigating anything about replays, the game or the build.

- **Unverified** means an agent saw it, not that it is true. Check it before building on it.
- **Found something that cost you time and is not written down?** Subagents end their report with `LEARNED: <finding> -- <evidence>`. The main session checks it and records it with `scripts/learn add`, in the same commit as the work.
- **Saw an existing one hold, or fail?** Record it with `learn see` or `learn dispute`, and your own evidence: what you ran and what it showed. Having read the note is not evidence.
- **Three independent sightings**, or one dispute, wait for the owner. Tell them. Only the owner promotes; `/review-learnings` walks them through it.
- If a finding contradicts a rule or a spec, correct that file in the same commit. If a test or lint rule can hold it, write that instead.

## Language

- **match** is one play session: `match_id`, `matchtime_s`, "this match". **game** is only a unit of a tournament series. Valve's `gametime` becomes `matchtime_s` where it enters our code.
- Deadlock's own names win over ours. Look a mechanic up on `deadlock.wiki` before asking or assuming.
- "Deadlock API" means the HTTP service only the backend calls. What the parser reads are Valve protobufs inside the replay, never "the API".
- Analytics follow the phases of a match: laning (roughly the first third), mid (rotations and team fights), late (final objectives). Boundaries are not settled.

## Principles

- **The contract changes first.** A field crossing a service boundary goes in the contract spec before any code. Use the `contract-change` skill.
- **Say what is not known.** A value the replay does not carry is absent, not zero and not estimated without a label.
- **Domain code is pure.** No web, database or network access. SQLModel as a base class is the one exception.
- **Run it before you call it true.** A claim about replay data needs a probe or test against a real replay, not a reading of types.

## Done

New behavior has tests that would fail without it. The service's checks pass in its container. Changes to parsing, transforms or a contract have been seen on a real match (`check-match` skill). `code-reviewer` and `test-auditor` have run, except on a trivial change. Anything skipped is said out loud.

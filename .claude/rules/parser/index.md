---
paths:
  - "parser/src/**/*.rs"
  - "parser/Cargo.toml"
---
# Parser

Rust and Axum. `POST /parse` takes a replay address, downloads and unpacks the replay, walks it with haste, and returns one JSON document. It never calls the Deadlock API.

## Layout

```
parser/src/
├── replay_parser.rs   # the haste Visitor: gates on match start, routes to trackers
├── domain/            # serialized output; every field is in the contract
├── entities/          # class hashes and field keys
├── tracking/          # one stateful tracker per thing followed: boss, creep, mid_boss, sinner
├── handlers/          # HTTP
├── demo/              # download, unpack, decode the address
└── utils/
```

`domain/` and `entities/` import nothing of ours. Trackers never import the visitor or a handler. Tests for `foo.rs` go in `foo/tests.rs`, declared at the bottom of `foo.rs`, so private fields stay reachable. No `mod.rs` for a module that has its own file.

## Commands

```bash
docker compose exec dashjump-parser cargo test
docker compose exec dashjump-parser cargo test creep_tracker
docker compose exec dashjump-parser cargo clippy -- -D warnings
docker compose exec dashjump-parser cargo fmt --check
```

`main` starts with 41 clippy findings, mostly unused items, and unformatted files (2026-12-29). They are to be cleared once the souls branch has merged. Until then compare against them: add none, and do not mix the clean-up into other work.

The container has the crates; the host does not. Do not look for their source under `~/.cargo`.

## Conventions

- Replays are untrusted input. A missing field or unknown entity is logged and skipped; it must not panic. `.unwrap()` on replay data is a defect.
- An unknown entity class reaching a `match` on the class hash has panicked in production. A new tracked class goes into every such `match`, with a test.
- Errors carry context: which entity, which second. Bad address 400, failed download 502, failed parse 500.
- Test the bad input beside the good: missing field, unknown class, empty replay.

## Testing on real data

The endpoint takes a base64url string: Valve's address, or the name of a replay already on disk. The backend builds it for you, so go through that: `GET http://localhost:8000/match/analysis/{match_id}`. Cached replays are in `parser/src/replays/`; the `check-match` skill has the steps.

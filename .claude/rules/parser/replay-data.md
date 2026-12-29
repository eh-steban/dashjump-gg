---
paths:
  - "parser/src/replay_parser.rs"
  - "parser/src/tracking/**"
  - "parser/src/entities/**"
  - "parser/src/domain/**"
---
# What a replay is like

## Time

A replay starts recording in the lobby, before the match. The parser drops those frames, so every array it emits is **match-relative**: index 0 is match second 0, in `positions`, every health timeline and every creep timeline.

- `match_start_time_s` comes from `m_pGameRules.m_flGameStartTime` on `CCitadelGameRulesProxy`, rounded. It is metadata. Adding it to an index, or skipping that many entries, is wrong.
- `match_duration_s` is the last match second and is the last index of `positions`, so the length reads as one more than the duration (from the code; not yet run). A larger difference means the tick-to-second boundary is off.
- Ticks run at 64 a second. Read `ctx.tick_interval()`; never write the rate down in the parser.
- The parser clock may run behind the in-game clock by about 17 seconds (`scripts/learn show parser-clock-runs-behind`). Allow for that when comparing with a time a person read off the screen.

## Entities

- An entity index is reused, within a match, for a new life or another thing. It identifies an entity only together with a time. Clear per-entity state on CREATE.
- DELETE is not death. It can arrive minutes later, or because of something else. For objectives, record health 0 at DELETE so later seconds do not carry the last value forward.
- Show an entity only in states known to be alive. A list of dead states misses the one nobody has seen.
- Field enums such as `m_NPCState` are in the replay's own tables, not in any `.proto`. The `replay-data` skill has the lookup path.

## Lane creeps

A creep is created once, rides the zipline and joins its lane, without a second CREATE. When it dies its slot is recycled in place: `life_state` goes DEAD to ALIVE, and that is a new creep in a new wave.

| `m_NPCState` | `m_lifeState` | Meaning | Emit |
|---|---|---|---|
| IDLE 1, ALERT 2, COMBAT 3 | ALIVE 0 | In lane | yes |
| INERT 6 | ALIVE 0 | Stunned, on the zipline, or freshly dead | only if health > 0 |
| INERT 6 | DYING 1, DEAD 2 | Returning to base | no |
| DYING 10, DEAD 12 | any | Dead | no |
| INIT 0, INVALID -1, anything else | any | Not in play | no |

The health check matters: a creep killed mid-lane can stay INERT and ALIVE, but its health reaches 0 in the tick of the fatal blow.

**A wave is creeps of one lane and team grouped by spawn time.** Zipline cages group within 5 seconds; the creeps they drop land 13-15 seconds later and look back 18 to join them. The id is fixed at the first spawn: `lane_team_spawnsec`. Grouping by position was tried and failed: creeps spread out as they leave the zipline and read as two waves, and a death renamed the wave.

## What to track per second

Things that move get a position every second. Things that stand still (sinners) get one snapshot at CREATE. Putting a still thing in the first group only adds identical rows.

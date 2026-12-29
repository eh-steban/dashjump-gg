---
name: replay-data
description: Find out what a Deadlock replay contains and prove it. Use for any question of the form "can we get X from a replay", before subscribing to a new message or entity, when a field reads as zero or missing, when an enum value is unknown, or before planning a feature on replay data.
---

# Replay data

Reference docs and generated types say what might be in a replay. Only a replay says what is. A plan built on the first without the second has already cost a rewrite.

## Steps

1. **Search what is known.** `scripts/learn find <words>`, then the reference:

   | Question | File in `private/specs/` |
   |---|---|
   | Which message, which fields, does it fire | `citadel-messages-reference.md` |
   | Post-match details, with per-player stats every few minutes (denies, souls, damage) | `citadel-gcmessages-common-reference.md` |
   | Which entity class, how many appear | `entity-types-reference.md`, `entity-types-runtime-census.md` |
   | What a field means | `entity-fields-reference.md` |
   | How to subscribe and read | `deadlock-api-haste-reference.md` |

2. **Look the mechanic up** on `deadlock.wiki` (`/Souls`, `/Trooper`, `/Denizen`, `/Soul_Urn`, ...). Balance changes: <https://forums.playdeadlock.com/forums/changelog.10/>.
3. **Pick the channel.** Something that happens: a message, in `on_packet`. Something that is: an entity field, in `on_entity`. Gold and currency messages did not fire in the broadcast replays we ran (`scripts/learn show gold-messages-stripped-from-replays`), so money comes from entities.
4. **Probe it.** Source lives in `private/engineering/tools/`. Copy one to `parser/src/bin/`, run it, delete the copy:

   ```bash
   docker compose exec dashjump-parser cargo run --bin <probe> -- /parser/src/replays/<match>.dem
   ```

   Sample once a second (`tick % 64 == 0`) at most, or log only on change. Sampling every tick buries the answer. Include something you know fires, so that silence means absence.
5. **Try a second replay** before calling it general. One match can lack an event by chance.
6. **Save before cleaning up.** Copy the probe back to `private/engineering/tools/` and write the finding with `scripts/learn add` first. Probes left in the working tree have been lost.
7. **Correct the reference doc** if it was wrong.

## Where names come from

- Class and field names are in the replay's own tables. `probe_all_entity_classes.rs` prints them; haste keeps only hashes. The values of enums such as `m_NPCState` are in no `.proto` either: watch them change in the inspector.
- Values as they change: open the replay in `blukai.github.io/haste-inspector`, go to tick = (match second + `match_start_time_s`) x 64.
- Our library is the `deadlock-api` fork of haste, with async visitor methods. That organization removed it, so `parser/Cargo.toml` pins the same commit elsewhere. Older examples from `blukai/haste` do not compile.
- Fetch GitHub files from `raw.githubusercontent.com` or the API. The `/tree/` pages hang.
- In Rust, `k_EUserMsg_BossKilled` is `KEUserMsgBossKilled`.

## Excuses

- **"The type has the field."** `CurrencyChanged` has every field we wanted and never fires.
- **"The probe found none, so it is not there."** Check the class name in the inspector first. The last three times it was the name.
- **"I will save the probe later."** Clean-up deleted one that held the only proof.
- **"The value looks about right."** Say what it should be before you run it, then compare.

## Finished when

You can state: the message or class and field; the replays you ran, by match id; the command and the lines it printed; what you compared it with; and how sure you are (**confirmed** by a run, **inferred** from types or docs, **unknown**). An inferred answer goes to the owner as inferred.

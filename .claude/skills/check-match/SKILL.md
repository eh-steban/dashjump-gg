---
name: check-match
description: Prove a change works on a real match, from replay to page. Use after changing parsing, a transform, a contract or a match view, before saying such work is done, and when a number on the page looks wrong.
---

# Check a real match

Unit tests here use small invented matches. They have passed while the page was wrong.

## Steps

1. **Choose a match.** Replays already on disk are in `parser/src/replays/`, named `<match id>.dem` or `<match id>_<salt>.dem`. 68182475 has walkers, sinners and three mid-boss cycles. 75972233 is a full 48-minute match used by most probes.
2. **Write down what you expect** before you look, from something other than our code: the game's rules, the in-game replay, or the Deadlock API's own summary.
3. **Start the stack with the parser**: `docker compose up -d`, or `scripts/wt start <name> --full`. The first Rust build takes minutes. In a worktree, use `scripts/wt exec <name>` in place of `docker compose exec` below, and its backend port from `scripts/wt list` in place of 8000; otherwise you test the main checkout. Check that the parser answers and that the replay file is on disk: the next step deletes a parse that only they can make again.
4. **Clear both cached copies** or you will be reading last week's parse. The browser keeps its own in localStorage: use a fresh profile, or clear it. The backend's:

   ```bash
   docker compose exec dashjump-db psql -U deadlock deadlock_db -c "delete from parsedmatch where match_id = <id>"
   ```

5. **Fetch it through the backend**: `curl -s localhost:8000/match/analysis/<id>`, saved to a scratch file, never into the repo. The response is large: read it with `jq`.
6. **Check the changed part**, then these, which break quietly:
   - `positions` has one more entry than `match_duration_s`, and twelve players appear.
   - At second 0 every player is at their own base.
   - A destroyed objective stays at health 0.
7. **Look at the page** for that match (`frontend-inspector` has a browser). Compare one number on screen with the same number in the response.

## Excuses

- **"The tests pass."** They pass on data we made up.
- **"It loaded, so it works."** An empty chart loads too.
- **"The difference is small."** A constant offset is a bug with a name. Find it.
- **"Docker is not running."** Then this is not checked. Say so.

## Finished when

You can give the match id, what you expected and why, what the response said, what the page showed, and confirm the cached copy was cleared first.

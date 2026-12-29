---
paths:
  - "frontend/src/**"
  - "frontend/tests/**"
  - "frontend/package.json"
---
# Frontend

React 19, TypeScript (strict), Vite, Tailwind 4. Charts use ECharts; Recharts is installed and unused.

## Layout

```
frontend/src/
├── pages/        # one per route
├── components/   # by feature: matchAnalysis, damageAnalysis, profile, login, common
├── hooks/        # fetching and shared state
├── api/          # HTTP, with ETag caching
├── services/     # pure transforms for display
├── domain/       # types; mirrors the backend contract
├── data/         # static game data
└── utils/
```

Aim for imports that point down this list, `domain/` and `utils/` importing nothing of ours, and fetching in pages and hooks rather than components. `ProfilePage.tsx` still fetches, and `data/` imports `domain/`.

## Commands

```bash
docker compose exec dashjump-frontend npx vitest run --browser.headless
docker compose exec dashjump-frontend npx tsc --noEmit
docker compose exec dashjump-frontend npm run build
```

The dev server already runs in the container; do not start another. `npm run build` does not check types. There is no ESLint here.

## Match time

`currentTick` is a match second and the index into every timeline. Do not offset it by `match_start_time_s`. The clock shown on the match page does add it today, which is under suspicion: read `scripts/learn show display-adds-match-start` before touching it.

## Minimap

- World units are the same for players, creeps and objectives (`WORLD_BOUNDS`). One conversion, `worldToMinimapPixels`, serves them all.
- Living creeps are drawn from `laneCreepData.creeps`; the pin where a wave died comes from `wave_meta`. A pin disappears once a newer wave of the same lane and team has died, so there is at most one per lane and team.
- The layers are SVG. If drawing every second becomes slow, canvas is the next step; nothing uses it yet.

## Showing data

- Each view answers a coaching question. If it does not change what a coach would say, it is decoration.
- Start with an ordinary chart. Save custom drawing for what coaches have asked for.
- Never rely on color alone; the two team colors are not enough for a colorblind reader.
- A gap in the data looks like a gap, not like zero.
- Every view that loads has a loading state, an error state with a retry, and an empty state.
- For anything visual, load the `dashjump-brand` skill.

## Tests

Vitest in a real browser (`vitest-browser-react`). Test what the user sees and does; find things by role, then by text. Mock the network, not our own functions.

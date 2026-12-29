---
paths:
  - "backend/**/*.py"
  - "backend/*.txt"
  - "backend/*.toml"
---
# Backend

FastAPI and SQLModel over PostgreSQL. It fetches a replay's address, asks the parser for its data, transforms it, caches it and serves it.

## Layout

```
backend/app/
├── api/           # routes: parse the request, call one use case, map errors
├── application/   # use_cases/: orchestration
├── domain/        # models and exceptions; pure
├── services/      # transforms (match_data, players_data, lane_pressure) and service clients
├── repo/          # database access; returns table models
├── infra/         # db, migrations, deadlock_api client, parser client
└── utils/
```

`domain/` imports nothing from the other layers; its models use SQLModel as their base class, and that is the only framework allowed there. `api/` holds no rules and no queries. New dependencies come in through FastAPI `Depends` or a constructor, never built inside a use case.

## Commands

```bash
docker compose exec dashjump-backend pytest
docker compose exec dashjump-backend pytest tests/test_match_api.py -x -q
docker compose exec dashjump-backend ruff check app/
docker compose exec dashjump-backend mypy app/
docker compose exec dashjump-backend alembic upgrade head
docker compose exec dashjump-backend alembic revision --autogenerate -m "description"
```

`tests/test_parsed_matches_repo.py` and `tests/test_users_repo.py` need a `deadlock_test_db` database that local Compose does not create. CI does. A connection error there is not your change.

## Conventions

- Services read as an action: `MatchDataService.transform`, `PlayersDataService.aggregate`. Plural when it handles many.
- A constant that is not obvious carries its source in a comment, or `TODO: verify -- <reason>`.
- Never edit a migration that has been applied. Test up and down.
- Errors: raise the exceptions in `domain/exceptions.py`; routes map them. Missing match 404, parser failure 502, bad data 500. A Deadlock API failure returns 404 on a new match and 500 on a cached one today; neither says there was an outage. Never return exception text from a 500.
- Logs carry `match_id` and never a token, a Steam session or a whole response body.
- A new top-level parser field that needs no transform has four places: `ParsedMatchResponse`, `TransformedMatchData`, `MatchDataService.transform`, and `AnalyzeMatchUseCase`, which builds the response field by field. Miss the last and the field silently keeps its default. No new service.

## Things that look wrong and are not

- `api/match.py` calls the Deadlock API even when the match is cached. It supplies fields the replay lacks.
- A parsed match is 15-18 MB of JSON in one PostgreSQL column. Moving it to object storage was evaluated and chosen, not built. Do not add more large data to the database.

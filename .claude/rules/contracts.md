---
paths:
  - "parser/src/domain/**"
  - "backend/app/domain/**"
  - "frontend/src/domain/**"
---
# Contracts between services

| Contract | Boundary | Changed by | Read by |
|---|---|---|---|
| `private/specs/contracts/parser-api.md` | parser to backend | parser work | backend |
| `private/specs/contracts/backend-api.md` | backend to frontend | backend work | frontend |

- The spec is the source of truth. Adding, removing, renaming or retyping a field starts there, then the producer, then every consumer, in one change. The `contract-change` skill has the steps.
- Read the spec, not the other service's code, to learn a field's type.
- JSON keys are snake_case in every service. An optional field is optional in the spec first.
- Any id or hash that is a u64 travels as a string (`INV-DATA-002`).
- Rust maps with integer keys arrive as JSON objects with string keys: type them `dict[str, ...]` in Python.
- The backend caches each parsed match under `schema_version` in `backend/app/api/match.py`. Bump it whenever a cached match would now be wrong or incomplete, which includes a new field.
- A change inside one service needs no spec update.

---
name: contract-change
description: Change a field that crosses between the parser, backend and frontend. Use when adding, removing, renaming or retyping anything in parser/src/domain, backend/app/domain response models or frontend/src/domain, or when a new field arrives as null, zero or undefined downstream.
---

# Contract change

Three services describe the same JSON in three languages, and nothing checks that they agree. A mismatch shows as an empty chart, not an error.

## Steps

1. **Write the spec first**: `private/specs/contracts/parser-api.md`, `backend-api.md`, or both. Name, type, required or optional, what null means, the unit.
2. **Say what it touches and what it does not.** Two short lists in the plan or your report. `grep -rn <field>` over all three services and their tests to make them.
3. **Producer.** Parser: the struct in `parser/src/domain/` and the tracker that fills it. Backend: the response model.
4. **Consumer.** Backend: `ParsedMatchResponse`, `TransformedMatchData`, `MatchDataService.transform`, and for a top-level field `AnalyzeMatchUseCase`, which builds the response field by field. Frontend: the type in `frontend/src/domain/` and its default.
5. **Fixtures** in both test suites. A fixture without the field keeps a broken path green.
6. **Bump `schema_version`** in `backend/app/api/match.py` if a cached match would now be wrong or incomplete.
7. **See it on a real match** with the `check-match` skill.

## Watch for

| In Rust | On the wire | Elsewhere |
|---|---|---|
| `u64` | must be a string | `str`, `string`; as a number JavaScript rounds it |
| `HashMap<u32, T>` | object with string keys | `dict[str, T]`, `Record<string, T>` |
| `Option<T>` | null | `T \| None`, `T \| null`; not a default of 0 |

## Excuses

- **"It is only a new optional field."** Cached matches will not have it. Bump the version.
- **"The types compile."** Each service compiles against its own copy.
- **"I will update the spec after."** Then the next service is written from the code, and the two drift.

## Finished when

The spec, producer, consumers and fixtures agree; each touched service's checks pass; and you can quote the field's value from a real match at the backend's response and on the page.

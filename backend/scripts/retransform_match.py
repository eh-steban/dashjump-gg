"""Dev script: re-transform a cached match without calling the parser.

Loads the raw ParsedMatchResponse from raw_payload_gzip, runs the current
MatchDataService.transform() logic, and overwrites match_data in-place.

Usage (from repo root):
    docker compose --project-directory /home/lifted/Code/dashjump-gg-<name> \
        exec dashjump-backend bash -c "PYTHONPATH=/backend python scripts/retransform_match.py <match_id>"

Options:
    --schema-version INT   Schema version to target (default: 1)
"""

import argparse
import asyncio
import sys

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.config import get_settings
from app.repo.parsed_matches_repo import ParsedMatchesRepo
from app.services.match_data_service import MatchDataService
from app.utils.http_cache import compute_etag
from app.utils.logger import get_logger

logger = get_logger(__name__)


async def retransform(match_id: int, schema_version: int) -> None:
    settings = get_settings()
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    repo = ParsedMatchesRepo()

    async with session_factory() as session:
        logger.info("Retransforming match %d (schema_version=%d)", match_id, schema_version)

        parsed_match = await repo.get_raw_parsed_match(match_id, schema_version, session)
        if parsed_match is None:
            logger.error(
                "Match %d not found in parsedmatch (schema_version=%d) -- "
                "raw_payload_gzip missing or row does not exist",
                match_id,
                schema_version,
            )
            sys.exit(1)

        transformed = MatchDataService.transform(parsed_match)
        etag = compute_etag(transformed.model_dump(), schema_version)

        await repo.update_match_data(match_id, schema_version, transformed.model_dump(), etag, session)

        logger.info("Done -- match %d retransformed successfully", match_id)


def main() -> None:
    parser = argparse.ArgumentParser(description="Re-transform a cached match from stored raw parser output.")
    parser.add_argument("match_id", type=int, help="Match ID to retransform")
    parser.add_argument("--schema-version", type=int, default=1, help="Schema version (default: 1)")
    args = parser.parse_args()

    asyncio.run(retransform(args.match_id, args.schema_version))


if __name__ == "__main__":
    main()

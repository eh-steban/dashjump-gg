import gzip
import json
from typing import Annotated, Optional
from fastapi.params import Depends
from sqlmodel import select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from app.domain.match_analysis import ParsedMatchResponse, TransformedMatchData
from app.infra.db.parsed_match import ParsedMatch
from app.infra.db.session import get_db_session
from app.domain.exceptions import (
    MatchDataUnavailableException,
    MatchParseException,
    MatchDataIntegrityException,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)

class ParsedMatchesRepo:
    async_session: Annotated[AsyncSession, Depends(get_db_session)]

    async def get_match_data(
        self,
        match_id: int,
        schema_version: int,
        session: Annotated[AsyncSession, Depends(get_db_session)],
    ) -> TransformedMatchData | None:
        try:
            logger.info(f"Fetching match_data for match_id={match_id}, schema_version={schema_version}")

            stmt = select(ParsedMatch).where(
                ParsedMatch.match_id == match_id,
                ParsedMatch.schema_version == schema_version,
            )
            result = await session.execute(stmt)
            record = result.scalar_one_or_none()

            if record is None:
                return None

            return TransformedMatchData(**record.match_data)

        except SQLAlchemyError as e:
            raise MatchDataIntegrityException(f"Fetch match_data failed: {e}")

    async def get_raw_gzip(
        self,
        match_id: int,
        schema_version: int,
        session: Annotated[AsyncSession, Depends(get_db_session)],
    ) -> Optional[bytes]:
        try:
            stmt = select(ParsedMatch.raw_payload_gzip).where(
                ParsedMatch.match_id == match_id,
                ParsedMatch.schema_version == schema_version,
            )
            result = await session.execute(stmt)
            return result.scalar_one_or_none()
        except SQLAlchemyError as e:
            raise MatchDataIntegrityException(f"Fetch raw_payload_gzip failed: {e}")

    async def create_parsed_match(
        self,
        match_id: int,
        schema_version: int,
        raw_payload_gzip: bytes,
        match_data: dict,
        etag: str,
        session: Annotated[AsyncSession, Depends(get_db_session)],
    ) -> None:
        try:
            parsed_match = ParsedMatch(
                match_id=match_id,
                schema_version=schema_version,
                raw_payload_gzip=raw_payload_gzip,
                match_data=match_data,
                etag=etag,
            )
            session.add(parsed_match)
            await session.commit()
            await session.refresh(parsed_match)
        except SQLAlchemyError as e:
            # Prefer DBAPI message if present; otherwise first arg or class name
            minimal = getattr(e, "orig", None)
            if minimal is None:
                minimal = e.args[0] if e.args else e.__class__.__name__
            logger.error("Create parsed match failed: %s", minimal)

    async def get_raw_parsed_match(
        self,
        match_id: int,
        schema_version: int,
        session: Annotated[AsyncSession, Depends(get_db_session)],
    ) -> ParsedMatchResponse | None:
        """Load, decompress, and deserialize the raw parser output for a match.

        Returns None if no row exists for (match_id, schema_version).
        """
        raw_gzip = await self.get_raw_gzip(match_id, schema_version, session)
        if raw_gzip is None:
            return None
        json_str = gzip.decompress(raw_gzip).decode("utf-8")
        raw_dict = json.loads(json_str)
        return ParsedMatchResponse(**raw_dict)

    async def update_match_data(
        self,
        match_id: int,
        schema_version: int,
        match_data: dict,
        etag: str,
        session: Annotated[AsyncSession, Depends(get_db_session)],
    ) -> None:
        """Overwrite match_data and etag for an existing row.

        Leaves raw_payload_gzip and created_at untouched.
        """
        try:
            stmt = (
                update(ParsedMatch)
                .where(
                    ParsedMatch.match_id == match_id,
                    ParsedMatch.schema_version == schema_version,
                )
                .values(match_data=match_data, etag=etag)
            )
            await session.execute(stmt)
            await session.commit()
        except SQLAlchemyError as e:
            raise MatchDataIntegrityException(f"Update match_data failed: {e}")

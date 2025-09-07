import json
from typing import Optional, List
from uuid import UUID

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_api_key
from app.models.base import Session, Analysis


class DatabaseService:
    """Service for database operations."""

    def __init__(self, db_session: AsyncSession):
        self.db = db_session

    async def get_or_create_session_by_api_key(self, api_key: str, llm_provider: str) -> Session:
        """Get existing session by API key hash or create new one."""
        api_key_hash = hash_api_key(api_key)

        # Check if session already exists
        stmt = select(Session).where(
            Session.api_key_hash == api_key_hash,
            Session.llm_provider == llm_provider,
        )
        result = await self.db.execute(stmt)
        existing_session = result.scalar_one_or_none()

        if existing_session:
            return existing_session

        # Create new session
        new_session = Session(api_key_hash=api_key_hash, llm_provider=llm_provider)
        self.db.add(new_session)
        await self.db.commit()
        await self.db.refresh(new_session)

        return new_session

    async def get_session_by_id(self, session_id: UUID) -> Optional[Session]:
        """Get session by ID."""
        stmt = select(Session).where(Session.id == session_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create_analysis(self, api_key: str, llm_provider: str, gene_name: str, disease_name: str) -> Analysis:
        """Create a new analysis record."""
        # Get or create session for this API key
        session = await self.get_or_create_session_by_api_key(api_key, llm_provider)

        analysis = Analysis(session_id=session.id, gene_name=gene_name, disease_name=disease_name, status='pending')
        self.db.add(analysis)
        await self.db.commit()
        await self.db.refresh(analysis)
        return analysis

    async def update_analysis(
        self,
        analysis_id: UUID,
        correlation_score: Optional[float] = None,
        llm_analysis: Optional[str] = None,
        scientific_data: Optional[dict] = None,
        status: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> Optional[Analysis]:
        """Update analysis with results."""
        stmt = select(Analysis).where(Analysis.id == analysis_id)
        result = await self.db.execute(stmt)
        analysis = result.scalar_one_or_none()

        if not analysis:
            return None

        if correlation_score is not None:
            analysis.correlation_score = correlation_score
        if llm_analysis is not None:
            analysis.llm_analysis = llm_analysis
        if scientific_data is not None:
            analysis.scientific_data = json.dumps(scientific_data)
        if status is not None:
            analysis.status = status
        if error_message is not None:
            analysis.error_message = error_message

        await self.db.commit()
        await self.db.refresh(analysis)
        return analysis

    async def get_analysis_by_id(self, analysis_id: UUID) -> Optional[Analysis]:
        """Get analysis by ID."""
        stmt = select(Analysis).where(Analysis.id == analysis_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_analyses_by_api_key(
        self, api_key: str, llm_provider: str, limit: int = 50, offset: int = 0
    ) -> List[Analysis]:
        """Get analyses for an API key."""
        # Find session by API key hash
        session = await self.get_or_create_session_by_api_key(api_key, llm_provider)

        stmt = (
            select(Analysis)
            .where(Analysis.session_id == session.id)
            .order_by(desc(Analysis.created_at))
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_analyses_by_session(self, session_id: UUID, limit: int = 50, offset: int = 0) -> List[Analysis]:
        """Get analyses for a session."""
        stmt = (
            select(Analysis)
            .where(Analysis.session_id == session_id)
            .order_by(desc(Analysis.created_at))
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

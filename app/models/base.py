from datetime import UTC, datetime
from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy import UUID as SQLALCHEMY_UUID, String, Text, Float, ForeignKey
from sqlalchemy import DateTime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


def get_current_time():
    return datetime.now(UTC)


class BaseTable(Base):
    __abstract__ = True

    id: Mapped[UUID] = mapped_column(SQLALCHEMY_UUID, primary_key=True, default=uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_current_time)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=get_current_time,
        onupdate=get_current_time,
    )


class Session(BaseTable):
    __tablename__ = 'sessions'

    api_key_hash: Mapped[str] = mapped_column(String(255), nullable=False)  # Hashed API key
    llm_provider: Mapped[str] = mapped_column(String(20), nullable=False)  # 'openai' or 'anthropic'

    # Relationship to analyses
    analyses: Mapped[list['Analysis']] = relationship('Analysis', back_populates='session')


class Analysis(BaseTable):
    __tablename__ = 'analyses'

    session_id: Mapped[UUID] = mapped_column(SQLALCHEMY_UUID, ForeignKey('sessions.id'), nullable=False)
    gene_name: Mapped[str] = mapped_column(String(100), nullable=False)
    disease_name: Mapped[str] = mapped_column(String(200), nullable=False)
    correlation_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    llm_analysis: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    scientific_data: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON data from APIs
    status: Mapped[str] = mapped_column(String(20), default='pending')  # 'pending', 'completed', 'failed'
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationship to session
    session: Mapped['Session'] = relationship('Session', back_populates='analyses')

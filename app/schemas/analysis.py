from datetime import datetime
from typing import Dict, List
from uuid import UUID

from pydantic import BaseModel, Field, SecretStr


class AnalysisRequest(BaseModel):
    gene_name: str = Field(..., min_length=1, max_length=100)
    disease_name: str = Field(..., min_length=1, max_length=200)
    api_key: SecretStr = Field(..., min_length=1)
    llm_provider: str = Field(..., pattern='^(openai|anthropic)$')
    model: str | None = None  # Optional model selection


class AnalysisResponse(BaseModel):
    id: UUID
    session_id: UUID
    gene_name: str
    disease_name: str
    correlation_score: float | None = None
    llm_analysis: str | None = None
    scientific_data: str | None = None
    status: str
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AnalysisListResponse(BaseModel):
    analyses: list[AnalysisResponse]
    total: int


class AnalysisHistoryRequest(BaseModel):
    api_key: SecretStr = Field(..., min_length=1)
    llm_provider: str = Field(..., pattern='^(openai|anthropic)$')
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class AvailableModelsResponse(BaseModel):
    providers: Dict[str, List[str]]

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.db import get_async_session
from app.services.database import DatabaseService
from app.services.opentargets import OpenTargetsService
from app.services.llm import LLMService, get_available_models, get_default_model, LLMProvider
from app.schemas.analysis import (
    AnalysisRequest,
    AnalysisResponse,
    AnalysisListResponse,
    AnalysisHistoryRequest,
    AvailableModelsResponse,
)

router = APIRouter(prefix='/analysis', tags=['analysis'])


@router.get('/models', response_model=AvailableModelsResponse)
async def get_available_models_endpoint():
    """Get available LLM models."""
    return AvailableModelsResponse(providers=get_available_models())


@router.post('/', response_model=AnalysisResponse)
async def create_analysis(
    analysis_request: AnalysisRequest, background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_async_session)
):
    """Create a new gene-disease analysis."""
    db_service = DatabaseService(db)

    # Create analysis record (this will also create/get session)
    analysis = await db_service.create_analysis(
        api_key=analysis_request.api_key.get_secret_value(),
        llm_provider=analysis_request.llm_provider,
        gene_name=analysis_request.gene_name,
        disease_name=analysis_request.disease_name,
    )

    # Start background analysis
    background_tasks.add_task(
        run_analysis,
        analysis.id,
        analysis_request.gene_name,
        analysis_request.disease_name,
        analysis_request.llm_provider,
        analysis_request.model or get_default_model(LLMProvider(analysis_request.llm_provider)),
        analysis_request.api_key.get_secret_value(),
    )

    return AnalysisResponse.model_validate(analysis)


@router.get('/{analysis_id}', response_model=AnalysisResponse)
async def get_analysis(analysis_id: UUID, db: AsyncSession = Depends(get_async_session)):
    """Get analysis by ID."""
    db_service = DatabaseService(db)
    analysis = await db_service.get_analysis_by_id(analysis_id)

    if not analysis:
        raise HTTPException(status_code=404, detail='Analysis not found')

    return AnalysisResponse.from_orm(analysis)


@router.post('/history', response_model=AnalysisListResponse)
async def get_analysis_history(history_request: AnalysisHistoryRequest, db: AsyncSession = Depends(get_async_session)):
    """Get analysis history for an API key."""
    db_service = DatabaseService(db)

    analyses = await db_service.get_analyses_by_api_key(
        api_key=history_request.api_key.get_secret_value(),
        llm_provider=history_request.llm_provider,
        limit=history_request.limit,
        offset=history_request.offset,
    )

    return AnalysisListResponse(
        analyses=[AnalysisResponse.from_orm(analysis) for analysis in analyses], total=len(analyses)
    )


@router.get('/session/{session_id}', response_model=AnalysisListResponse)
async def get_session_analyses(
    session_id: UUID, limit: int = 50, offset: int = 0, db: AsyncSession = Depends(get_async_session)
):
    """Get analyses for a session (legacy endpoint)."""
    db_service = DatabaseService(db)

    # Verify session exists
    session = await db_service.get_session_by_id(session_id)
    if not session:
        raise HTTPException(status_code=404, detail='Session not found')

    analyses = await db_service.get_analyses_by_session(session_id, limit, offset)

    return AnalysisListResponse(
        analyses=[AnalysisResponse.from_orm(analysis) for analysis in analyses], total=len(analyses)
    )


async def run_analysis(analysis_id: UUID, gene_name: str, disease_name: str, provider: str, model: str, api_key: str):
    """Background task to run gene-disease analysis."""
    from app.core.db import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        db_service = DatabaseService(db)

        try:
            # Update status to running
            await db_service.update_analysis(analysis_id, status='running')

            # Get scientific data from OpenTargets
            opentargets_service = OpenTargetsService()
            scientific_data = await opentargets_service.get_comprehensive_gene_disease_data(gene_name, disease_name)

            if scientific_data.get('error'):
                await db_service.update_analysis(analysis_id, status='failed', error_message=scientific_data['error'])
                return

            # Run LLM analysis
            llm_service = LLMService(provider, model, api_key)
            analysis_text, correlation_score = await llm_service.analyze_gene_disease_correlation(
                scientific_data.get('gene', {}), scientific_data.get('disease', {}), scientific_data.get('associations')
            )

            if analysis_text is None:
                await db_service.update_analysis(
                    analysis_id,
                    status='failed',
                    error_message='LLM analysis failed - please check your API key and quota',
                )
                return

            # Update analysis with results
            await db_service.update_analysis(
                analysis_id,
                correlation_score=correlation_score,
                llm_analysis=analysis_text,
                scientific_data=scientific_data,
                status='completed',
            )

            await opentargets_service.close()

        except Exception as e:
            await db_service.update_analysis(analysis_id, status='failed', error_message=str(e))

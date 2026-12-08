from asyncio import run
from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from sqlalchemy.orm import Session

from reqai.api.dependencies import get_session, get_verified_identity
from reqai.api.v1.pagination import decode_cursor, encode_cursor
from reqai.api.v1.schemas.analysis import (
    AnalysisCreateRequest,
    AnalysisErrorResponse,
    AnalysisListResponse,
    AnalysisResponse,
)
from reqai.application.ports.analysis_repository import (
    AnalysisIdempotencyConflict,
    AnalysisNotFound,
    AnalysisQuotaExceeded,
)
from reqai.application.use_cases.analyze_requirement import AnalyzeRequirement
from reqai.domain.analysis import AnalysisExecution, AnalysisStatus
from reqai.domain.identity import VerifiedIdentity
from reqai.infrastructure.database.analysis_repository import SqlAlchemyAnalysisRepository

router = APIRouter(tags=["analysis"])


def _response(analysis: AnalysisExecution) -> AnalysisResponse:
    error = None
    if analysis.error_code:
        error = AnalysisErrorResponse(
            code=analysis.error_code,
            message=analysis.error_message or "A análise não pôde ser concluída.",
        )
    return AnalysisResponse(
        id=UUID(analysis.id),
        requirement_id=UUID(analysis.requirement_id),
        version_id=UUID(analysis.version_id),
        status=analysis.status,
        result=analysis.result,
        error=error,
        provider=analysis.provider,
        model_id=analysis.model_id,
        prompt_version=analysis.prompt_version,
        schema_version=analysis.schema_version,
        strategy=analysis.strategy,
        tokens_in=analysis.tokens_in,
        tokens_out=analysis.tokens_out,
        latency_ms=analysis.latency_ms,
        started_at=analysis.started_at,
        finished_at=analysis.finished_at,
        is_fake=analysis.is_fake,
    )


def _raise_not_found(action: Callable):
    try:
        return action()
    except AnalysisNotFound as exc:
        raise HTTPException(status_code=404, detail="Analysis not found.") from exc


@router.post(
    "/requirements/{requirement_id}/analyses",
    response_model=AnalysisResponse,
    status_code=201,
    responses={200: {"model": AnalysisResponse}, 202: {"model": AnalysisResponse}},
)
def create_analysis(
    requirement_id: UUID,
    body: AnalysisCreateRequest,
    response: Response,
    request: Request,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=255)],
) -> AnalysisResponse:
    repository = SqlAlchemyAnalysisRepository(session)
    use_case = AnalyzeRequirement(
        repository,
        request.app.state.analysis_llm_provider,
        request.app.state.llm_generation_config,
        request.app.state.settings.max_calls_per_day,
    )
    try:
        analysis, reused = run(
            use_case.execute(
                str(requirement_id),
                str(body.version_id),
                identity.subject,
                idempotency_key,
            )
        )
    except AnalysisNotFound as exc:
        raise HTTPException(status_code=404, detail="Requirement or version not found.") from exc
    except AnalysisIdempotencyConflict as exc:
        raise HTTPException(
            status_code=409,
            detail="This idempotency key was already used with a different version.",
        ) from exc
    except AnalysisQuotaExceeded as exc:
        raise HTTPException(
            status_code=429, detail="The daily analysis limit was reached."
        ) from exc
    if analysis.status == AnalysisStatus.PROCESSANDO:
        response.status_code = 202
    elif reused:
        response.status_code = 200
    else:
        response.status_code = 201
    return _response(analysis)


@router.get(
    "/requirements/{requirement_id}/analyses",
    response_model=AnalysisListResponse,
)
def list_analyses(
    requirement_id: UUID,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
    version_id: Annotated[UUID | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
) -> AnalysisListResponse:
    try:
        position = decode_cursor(cursor)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid cursor.") from exc
    repository = SqlAlchemyAnalysisRepository(session)
    try:
        page = repository.list_for_requirement(
            str(requirement_id),
            identity.subject,
            str(version_id) if version_id else None,
            limit,
            position,
        )
    except AnalysisNotFound as exc:
        raise HTTPException(status_code=404, detail="Requirement not found.") from exc
    return AnalysisListResponse(
        items=[_response(item) for item in page.items],
        next_cursor=encode_cursor(page.next_cursor),
    )


@router.get("/analyses/{analysis_id}", response_model=AnalysisResponse)
def get_analysis(
    analysis_id: UUID,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
) -> AnalysisResponse:
    analysis = _raise_not_found(
        lambda: SqlAlchemyAnalysisRepository(session).get(str(analysis_id), identity.subject)
    )
    return _response(analysis)

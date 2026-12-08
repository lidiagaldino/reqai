from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from reqai.api.dependencies import get_session, get_verified_identity
from reqai.api.v1.pagination import decode_cursor, encode_cursor
from reqai.api.v1.schemas.requirement import (
    RequirementCreateRequest,
    RequirementListResponse,
    RequirementResponse,
    RequirementSummaryResponse,
    RequirementUpdateRequest,
    RequirementVersionListResponse,
    RequirementVersionResponse,
)
from reqai.application.errors.projects import (
    ProjectNotFound,
    RequirementNotFound,
    VersionConflict,
)
from reqai.application.use_cases.requirements import (
    CreateRequirement,
    GetRequirement,
    ListRequirements,
    ListRequirementVersions,
    UpdateRequirement,
)
from reqai.domain.identity import VerifiedIdentity
from reqai.domain.requirement import (
    Requirement,
    RequirementState,
    RequirementSummary,
    RequirementVersion,
)
from reqai.infrastructure.database.project_repository import SqlAlchemyProjectRepository
from reqai.infrastructure.database.requirement_repository import SqlAlchemyRequirementRepository

router = APIRouter(tags=["requirements"])


def _execute[Result](
    session: Session,
    action: Callable[[], Result],
    *,
    commit: bool = False,
) -> Result:
    try:
        result = action()
        if commit:
            session.commit()
        return result
    except ProjectNotFound as exc:
        session.rollback()
        raise HTTPException(status_code=404, detail="Project not found.") from exc
    except RequirementNotFound as exc:
        session.rollback()
        raise HTTPException(status_code=404, detail="Requirement not found.") from exc
    except VersionConflict as exc:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="The requirement changed. Reload it before saving.",
        ) from exc
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="The requirement change conflicts with existing data.",
        ) from exc


def _version_response(version: RequirementVersion) -> RequirementVersionResponse:
    return RequirementVersionResponse(
        id=UUID(version.id),
        requirement_id=UUID(version.requirement_id),
        number=version.number,
        title=version.title,
        story=version.story,
        context_snapshot=version.context_snapshot,
        content_hash=version.content_hash,
        created_by=version.created_by,
        author_email=version.author_email,
        created_at=version.created_at,
    )


def _requirement_response(requirement: Requirement) -> RequirementResponse:
    return RequirementResponse(
        id=UUID(requirement.id),
        project_id=UUID(requirement.project_id),
        state=requirement.state,
        revision=requirement.revision,
        current_version=_version_response(requirement.current_version),
        created_by=requirement.created_by,
        created_at=requirement.created_at,
    )


def _summary_response(summary: RequirementSummary) -> RequirementSummaryResponse:
    return RequirementSummaryResponse(
        id=UUID(summary.id),
        project_id=UUID(summary.project_id),
        state=summary.state,
        revision=summary.revision,
        version_id=UUID(summary.version_id),
        title=summary.title,
        story=summary.story,
        created_at=summary.created_at,
    )


@router.post(
    "/projects/{project_id}/requirements",
    response_model=RequirementResponse,
    status_code=201,
)
def create_requirement(
    project_id: UUID,
    body: RequirementCreateRequest,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
) -> RequirementResponse:
    requirement = _execute(
        session,
        lambda: CreateRequirement(
            SqlAlchemyRequirementRepository(session), SqlAlchemyProjectRepository(session)
        ).execute(str(project_id), identity.subject, body.title, body.story),
        commit=True,
    )
    return _requirement_response(requirement)


@router.get(
    "/projects/{project_id}/requirements",
    response_model=RequirementListResponse,
)
def list_requirements(
    project_id: UUID,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
    query: Annotated[str | None, Query(alias="q", max_length=500)] = None,
    state: Annotated[RequirementState | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
) -> RequirementListResponse:
    try:
        position = decode_cursor(cursor)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid cursor.") from exc
    page = _execute(
        session,
        lambda: ListRequirements(
            SqlAlchemyRequirementRepository(session), SqlAlchemyProjectRepository(session)
        ).execute(str(project_id), identity.subject, query, state, limit, position),
    )
    return RequirementListResponse(
        items=[_summary_response(item) for item in page.items],
        next_cursor=encode_cursor(page.next_cursor),
    )


@router.get("/requirements/{requirement_id}", response_model=RequirementResponse)
def get_requirement(
    requirement_id: UUID,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
) -> RequirementResponse:
    requirement = _execute(
        session,
        lambda: GetRequirement(SqlAlchemyRequirementRepository(session)).execute(
            str(requirement_id), identity.subject
        ),
    )
    return _requirement_response(requirement)


@router.put("/requirements/{requirement_id}", response_model=RequirementResponse)
def update_requirement(
    requirement_id: UUID,
    body: RequirementUpdateRequest,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
) -> RequirementResponse:
    requirement = _execute(
        session,
        lambda: UpdateRequirement(SqlAlchemyRequirementRepository(session)).execute(
            str(requirement_id),
            identity.subject,
            body.title,
            body.story,
            str(body.base_version_id),
            body.revision,
        ),
        commit=True,
    )
    return _requirement_response(requirement)


@router.get(
    "/requirements/{requirement_id}/versions",
    response_model=RequirementVersionListResponse,
)
def list_requirement_versions(
    requirement_id: UUID,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
) -> RequirementVersionListResponse:
    try:
        position = decode_cursor(cursor)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid cursor.") from exc
    page = _execute(
        session,
        lambda: ListRequirementVersions(SqlAlchemyRequirementRepository(session)).execute(
            str(requirement_id), identity.subject, limit, position
        ),
    )
    return RequirementVersionListResponse(
        items=[_version_response(item) for item in page.items],
        next_cursor=encode_cursor(page.next_cursor),
    )


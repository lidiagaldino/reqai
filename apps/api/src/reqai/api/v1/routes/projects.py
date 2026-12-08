from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from reqai.api.dependencies import get_session, get_verified_identity
from reqai.api.v1.pagination import decode_cursor, encode_cursor
from reqai.api.v1.schemas.project import (
    ProjectCreateRequest,
    ProjectListResponse,
    ProjectResponse,
    ProjectSummaryResponse,
    ProjectUpdateRequest,
)
from reqai.application.errors.projects import ProjectConflict, ProjectNotFound
from reqai.application.errors.workspaces import WorkspaceForbidden
from reqai.application.use_cases.projects import (
    CreateProject,
    DeleteProject,
    GetProject,
    ListProjects,
    UpdateProject,
)
from reqai.domain.identity import VerifiedIdentity
from reqai.domain.project import Project, ProjectSummary
from reqai.infrastructure.database.project_repository import SqlAlchemyProjectRepository
from reqai.infrastructure.database.workspace_repository import SqlAlchemyWorkspaceRepository

router = APIRouter(tags=["projects"])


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
    except ProjectConflict as exc:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="The project changed. Reload it before saving.",
        ) from exc
    except WorkspaceForbidden as exc:
        session.rollback()
        raise HTTPException(status_code=403, detail="OWNER role is required.") from exc
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="The project change conflicts with existing data.",
        ) from exc


def _project_response(project: Project) -> ProjectResponse:
    return ProjectResponse(
        id=UUID(project.id),
        workspace_id=UUID(project.workspace_id),
        name=project.name,
        context=project.context,
        revision=project.revision,
        created_by=project.created_by,
        created_at=project.created_at,
    )


def _project_summary_response(project: ProjectSummary) -> ProjectSummaryResponse:
    return ProjectSummaryResponse(
        id=UUID(project.id),
        workspace_id=UUID(project.workspace_id),
        name=project.name,
        revision=project.revision,
        created_by=project.created_by,
        created_at=project.created_at,
    )


@router.post("/workspaces/{workspace_id}/projects", response_model=ProjectResponse, status_code=201)
def create_project(
    workspace_id: UUID,
    body: ProjectCreateRequest,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
) -> ProjectResponse:
    project = _execute(
        session,
        lambda: CreateProject(
            SqlAlchemyProjectRepository(session),
            SqlAlchemyWorkspaceRepository(session),
        ).execute(str(workspace_id), identity.subject, body.name, body.context),
        commit=True,
    )
    return _project_response(project)


@router.get("/workspaces/{workspace_id}/projects", response_model=ProjectListResponse)
def list_projects(
    workspace_id: UUID,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
) -> ProjectListResponse:
    try:
        position = decode_cursor(cursor)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid cursor.") from exc
    page = _execute(
        session,
        lambda: ListProjects(
            SqlAlchemyProjectRepository(session),
            SqlAlchemyWorkspaceRepository(session),
        ).execute(str(workspace_id), identity.subject, limit, position),
    )
    return ProjectListResponse(
        items=[_project_summary_response(item) for item in page.items],
        next_cursor=encode_cursor(page.next_cursor),
    )


@router.get("/projects/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: UUID,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
) -> ProjectResponse:
    project = _execute(
        session,
        lambda: GetProject(SqlAlchemyProjectRepository(session)).execute(
            str(project_id), identity.subject
        ),
    )
    return _project_response(project)


@router.patch("/projects/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: UUID,
    body: ProjectUpdateRequest,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
) -> ProjectResponse:
    project = _execute(
        session,
        lambda: UpdateProject(SqlAlchemyProjectRepository(session)).execute(
            str(project_id), identity.subject, body.name, body.context, body.revision
        ),
        commit=True,
    )
    return _project_response(project)


@router.delete("/projects/{project_id}", status_code=204, response_class=Response)
def delete_project(
    project_id: UUID,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
) -> Response:
    _execute(
        session,
        lambda: DeleteProject(SqlAlchemyProjectRepository(session)).execute(
            str(project_id), identity.subject
        ),
        commit=True,
    )
    return Response(status_code=204)


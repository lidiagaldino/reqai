from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from reqai.api.dependencies import get_session, get_verified_identity
from reqai.api.v1.pagination import decode_cursor, encode_cursor
from reqai.api.v1.schemas.workspace import (
    WorkspaceCreateRequest,
    WorkspaceListResponse,
    WorkspaceMemberCreateRequest,
    WorkspaceMemberListResponse,
    WorkspaceMemberResponse,
    WorkspaceResponse,
    WorkspaceUpdateRequest,
)
from reqai.application.errors.workspaces import (
    DuplicateMembership,
    LastOwnerRequired,
    MemberNotFound,
    MemberUnavailable,
    WorkspaceForbidden,
    WorkspaceNotFound,
)
from reqai.application.use_cases.workspaces import (
    AddWorkspaceMember,
    CreateWorkspace,
    ListWorkspaceMembers,
    ListWorkspaces,
    RemoveWorkspaceMember,
    RenameWorkspace,
)
from reqai.domain.identity import VerifiedIdentity
from reqai.domain.workspace import Workspace, WorkspaceMember, WorkspaceRole, WorkspaceSummary
from reqai.infrastructure.database.user_repository import SqlAlchemyUserRepository
from reqai.infrastructure.database.workspace_repository import SqlAlchemyWorkspaceRepository

router = APIRouter(prefix="/workspaces", tags=["workspaces"])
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
    except WorkspaceNotFound as exc:
        session.rollback()
        raise HTTPException(status_code=404, detail="Workspace not found.") from exc
    except WorkspaceForbidden as exc:
        session.rollback()
        raise HTTPException(status_code=403, detail="OWNER role is required.") from exc
    except MemberUnavailable as exc:
        session.rollback()
        raise HTTPException(status_code=404, detail="Unable to add this member.") from exc
    except DuplicateMembership as exc:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="This user is already a workspace member.",
        ) from exc
    except MemberNotFound as exc:
        session.rollback()
        raise HTTPException(status_code=404, detail="Workspace member not found.") from exc
    except LastOwnerRequired as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="At least one OWNER must remain.") from exc
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="The workspace change conflicts with existing data.",
        ) from exc


def _workspace_response(
    workspace: Workspace | WorkspaceSummary,
    role: WorkspaceRole = WorkspaceRole.OWNER,
) -> WorkspaceResponse:
    return WorkspaceResponse(
        id=UUID(workspace.id),
        name=workspace.name,
        role=workspace.role if isinstance(workspace, WorkspaceSummary) else role,
        created_at=workspace.created_at,
    )


def _member_response(member: WorkspaceMember) -> WorkspaceMemberResponse:
    return WorkspaceMemberResponse(
        user_id=member.user_id,
        email=member.email,
        role=member.role,
        created_at=member.created_at,
    )


@router.post("", response_model=WorkspaceResponse, status_code=201)
def create_workspace(
    body: WorkspaceCreateRequest,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
) -> WorkspaceResponse:
    def create() -> Workspace:
        # A valid JWT may reach this route before the browser has called GET /me.
        SqlAlchemyUserRepository(session).save_identity(identity)
        return CreateWorkspace(SqlAlchemyWorkspaceRepository(session)).execute(
            body.name, identity.subject
        )

    workspace = _execute(session, create, commit=True)
    return _workspace_response(workspace)


@router.get("", response_model=WorkspaceListResponse)
def list_workspaces(
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
) -> WorkspaceListResponse:
    try:
        position = decode_cursor(cursor)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid cursor.") from exc
    page = ListWorkspaces(SqlAlchemyWorkspaceRepository(session)).execute(
        identity.subject, limit, position
    )
    return WorkspaceListResponse(
        items=[_workspace_response(item) for item in page.items],
        next_cursor=encode_cursor(page.next_cursor),
    )


@router.patch("/{workspace_id}", response_model=WorkspaceResponse)
def update_workspace(
    workspace_id: UUID,
    body: WorkspaceUpdateRequest,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
) -> WorkspaceResponse:
    workspace = _execute(
        session,
        lambda: RenameWorkspace(SqlAlchemyWorkspaceRepository(session)).execute(
            str(workspace_id), identity.subject, body.name
        ),
        commit=True,
    )
    return _workspace_response(workspace)


@router.get("/{workspace_id}/members", response_model=WorkspaceMemberListResponse)
def list_workspace_members(
    workspace_id: UUID,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
) -> WorkspaceMemberListResponse:
    try:
        position = decode_cursor(cursor)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid cursor.") from exc
    page = _execute(
        session,
        lambda: ListWorkspaceMembers(SqlAlchemyWorkspaceRepository(session)).execute(
            str(workspace_id), identity.subject, limit, position
        ),
    )
    return WorkspaceMemberListResponse(
        items=[_member_response(member) for member in page.items],
        next_cursor=encode_cursor(page.next_cursor),
    )


@router.post(
    "/{workspace_id}/members",
    response_model=WorkspaceMemberResponse,
    status_code=201,
)
def add_workspace_member(
    workspace_id: UUID,
    body: WorkspaceMemberCreateRequest,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
) -> WorkspaceMemberResponse:
    member = _execute(
        session,
        lambda: AddWorkspaceMember(SqlAlchemyWorkspaceRepository(session)).execute(
            str(workspace_id), identity.subject, body.email
        ),
        commit=True,
    )
    return _member_response(member)


@router.delete("/{workspace_id}/members/{user_id}", status_code=204)
def remove_workspace_member(
    workspace_id: UUID,
    user_id: str,
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
) -> Response:
    _execute(
        session,
        lambda: RemoveWorkspaceMember(SqlAlchemyWorkspaceRepository(session)).execute(
            str(workspace_id), identity.subject, user_id
        ),
        commit=True,
    )
    return Response(status_code=204)

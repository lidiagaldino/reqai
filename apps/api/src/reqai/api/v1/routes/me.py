from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from reqai.api.dependencies import get_session, get_verified_identity
from reqai.api.v1.schemas.user import UserResponse
from reqai.application.use_cases.synchronize_identity import SynchronizeIdentity
from reqai.domain.identity import VerifiedIdentity
from reqai.infrastructure.database.user_repository import SqlAlchemyUserRepository

router = APIRouter()


@router.get("/me", response_model=UserResponse)
def read_me(
    identity: Annotated[VerifiedIdentity, Depends(get_verified_identity)],
    session: Annotated[Session, Depends(get_session)],
) -> UserResponse:
    use_case = SynchronizeIdentity(SqlAlchemyUserRepository(session))
    try:
        user = use_case.execute(identity)
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="The authenticated profile could not be synchronized.",
        ) from exc
    return UserResponse(id=user.id, email=user.email_normalized, created_at=user.created_at)


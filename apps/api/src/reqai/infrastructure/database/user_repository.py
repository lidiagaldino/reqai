from datetime import UTC, datetime

from sqlalchemy.orm import Session

from reqai.domain.identity import VerifiedIdentity
from reqai.domain.user import User
from reqai.infrastructure.database.models import UserModel


class SqlAlchemyUserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def find_by_id(self, user_id: str) -> User | None:
        model = self._session.get(UserModel, user_id)
        return self._to_domain(model) if model is not None else None

    def save_identity(self, identity: VerifiedIdentity) -> User:
        model = self._session.get(UserModel, identity.subject)
        if model is None:
            model = UserModel(
                id=identity.subject,
                email_normalized=identity.email_normalized,
                created_at=datetime.now(UTC),
            )
            self._session.add(model)
            self._session.flush()
        elif model.email_normalized != identity.email_normalized:
            model.email_normalized = identity.email_normalized
            self._session.flush()
        return self._to_domain(model)

    @staticmethod
    def _to_domain(model: UserModel) -> User:
        return User(
            id=model.id,
            email_normalized=model.email_normalized,
            created_at=model.created_at,
        )


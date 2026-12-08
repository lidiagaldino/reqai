from typing import Protocol

from reqai.domain.identity import VerifiedIdentity
from reqai.domain.user import User


class UserRepository(Protocol):
    def find_by_id(self, user_id: str) -> User | None: ...

    def save_identity(self, identity: VerifiedIdentity) -> User: ...


from reqai.application.ports.user_repository import UserRepository
from reqai.domain.identity import VerifiedIdentity
from reqai.domain.user import User


class SynchronizeIdentity:
    def __init__(self, users: UserRepository) -> None:
        self._users = users

    def execute(self, identity: VerifiedIdentity) -> User:
        return self._users.save_identity(identity)


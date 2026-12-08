import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from reqai.application.errors.workspaces import LastOwnerRequired
from reqai.domain.workspace import WorkspaceRole
from reqai.infrastructure.database import Base, make_engine
from reqai.infrastructure.database.models import MembershipModel, UserModel, WorkspaceModel
from reqai.infrastructure.database.workspace_repository import SqlAlchemyWorkspaceRepository

pytestmark = pytest.mark.integration


def test_concurrent_owner_removals_leave_one_owner() -> None:
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url or "test" not in database_url.casefold():
        pytest.fail("TEST_DATABASE_URL must point to a disposable PostgreSQL test database")

    engine = make_engine(database_url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    workspace_id = str(uuid4())
    owner_a = "workspace-owner-a"
    owner_b = "workspace-owner-b"
    now = datetime.now(UTC)

    with factory.begin() as session:
        session.add_all(
            [
                UserModel(id=owner_a, email_normalized="owner-a@example.com", created_at=now),
                UserModel(id=owner_b, email_normalized="owner-b@example.com", created_at=now),
            ]
        )
        session.flush()
        session.add(
            WorkspaceModel(
                id=workspace_id,
                name="Lock test",
                created_by=owner_a,
                created_at=now,
            )
        )
        session.flush()
        session.add_all(
            [
                MembershipModel(
                    workspace_id=workspace_id,
                    user_id=owner_a,
                    role=WorkspaceRole.OWNER.value,
                    created_at=now,
                ),
                MembershipModel(
                    workspace_id=workspace_id,
                    user_id=owner_b,
                    role=WorkspaceRole.OWNER.value,
                    created_at=now,
                ),
            ]
        )

    def remove_other_owner(actor_id: str, target_id: str) -> str:
        with factory() as session:
            repository = SqlAlchemyWorkspaceRepository(session)
            if repository.get_access(workspace_id, actor_id, lock=True) is None:
                session.rollback()
                return "actor-removed"
            try:
                repository.remove_member(workspace_id, target_id)
                session.commit()
                return "removed"
            except LastOwnerRequired:
                session.rollback()
                return "last-owner-protected"

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(remove_other_owner, owner_a, owner_b),
                executor.submit(remove_other_owner, owner_b, owner_a),
            ]
            outcomes = [future.result(timeout=15) for future in futures]

        assert outcomes.count("removed") == 1
        assert outcomes.count("actor-removed") == 1
        with factory() as session:
            owner_count = session.scalar(
                select(func.count())
                .select_from(MembershipModel)
                .where(
                    MembershipModel.workspace_id == workspace_id,
                    MembershipModel.role == WorkspaceRole.OWNER.value,
                )
            )
        assert owner_count == 1
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()

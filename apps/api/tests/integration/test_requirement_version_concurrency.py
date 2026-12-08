import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from reqai.application.errors.projects import VersionConflict
from reqai.domain.workspace import WorkspaceRole
from reqai.infrastructure.database import Base, make_engine
from reqai.infrastructure.database.models import (
    MembershipModel,
    ProjectModel,
    RequirementModel,
    RequirementVersionModel,
    UserModel,
    WorkspaceModel,
)
from reqai.infrastructure.database.requirement_repository import SqlAlchemyRequirementRepository

pytestmark = pytest.mark.integration


def test_concurrent_requirement_edits_create_one_revision() -> None:
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url or "test" not in database_url.casefold():
        pytest.fail("TEST_DATABASE_URL must point to a disposable PostgreSQL test database")

    engine = make_engine(database_url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    actor_id = "version-owner"
    workspace_id = str(uuid4())
    project_id = str(uuid4())
    requirement_id = str(uuid4())
    version_id = str(uuid4())
    now = datetime.now(UTC)

    with factory.begin() as session:
        session.add(UserModel(id=actor_id, email_normalized="owner@example.com", created_at=now))
        session.flush()
        session.add(
            WorkspaceModel(
                id=workspace_id,
                name="Version test",
                created_by=actor_id,
                created_at=now,
            )
        )
        session.flush()
        session.add_all(
            [
                MembershipModel(
                    workspace_id=workspace_id,
                    user_id=actor_id,
                    role=WorkspaceRole.OWNER.value,
                    created_at=now,
                ),
                ProjectModel(
                    id=project_id,
                    workspace_id=workspace_id,
                    name="Project",
                    context="Context",
                    revision=1,
                    created_by=actor_id,
                    created_at=now,
                ),
            ]
        )
        session.flush()
        session.add(
            RequirementModel(
                id=requirement_id,
                project_id=project_id,
                current_version_id=version_id,
                revision=1,
                created_by=actor_id,
                created_at=now,
            )
        )
        session.flush()
        session.add(
            RequirementVersionModel(
                id=version_id,
                requirement_id=requirement_id,
                number=1,
                title="Initial",
                story="As a user I can start.",
                context_snapshot="Context",
                content_hash="a" * 64,
                created_by=actor_id,
                created_at=now,
            )
        )

    def update() -> str:
        with factory() as session:
            repository = SqlAlchemyRequirementRepository(session)
            access = repository.get_access(requirement_id, actor_id, lock=True)
            assert access is not None
            try:
                repository.update(
                    requirement_id,
                    "Concurrent edit",
                    "As a user I can complete the action.",
                    access.project.context,
                    actor_id,
                    version_id,
                    1,
                )
                session.commit()
                return "saved"
            except VersionConflict:
                session.rollback()
                return "conflict"

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(update), executor.submit(update)]
            outcomes = [future.result(timeout=15) for future in futures]

        assert outcomes.count("saved") == 1
        assert outcomes.count("conflict") == 1
        with factory() as session:
            requirement = session.get(RequirementModel, requirement_id)
            versions = session.scalars(
                select(RequirementVersionModel)
                .where(RequirementVersionModel.requirement_id == requirement_id)
                .order_by(RequirementVersionModel.number)
            ).all()
        assert requirement is not None
        assert requirement.revision == 2
        assert len(versions) == 2
        assert versions[0].title == "Initial"
        assert versions[1].title == "Concurrent edit"
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()

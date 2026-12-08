import os
from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from reqai.infrastructure.database import Base
from reqai.infrastructure.database.models import (
    RequirementVersionModel,
    UserModel,
    WorkspaceModel,
)
from reqai.infrastructure.demo_seed import seed_demo_content

pytestmark = pytest.mark.integration


def test_demo_seed_creates_postgres_workspace_and_immutable_version() -> None:
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url or "test" not in database_url.casefold():
        pytest.fail("TEST_DATABASE_URL must point to a disposable PostgreSQL test database")

    engine = create_engine(database_url, pool_pre_ping=True)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    try:
        with factory.begin() as session:
            session.add(
                UserModel(
                    id="demo-postgres-owner",
                    email_normalized="demo@example.test",
                    created_at=datetime.now(UTC),
                )
            )
            session.flush()
            first = seed_demo_content(session, "demo-postgres-owner")

        with factory.begin() as session:
            second = seed_demo_content(session, "demo-postgres-owner")
            workspace = session.get(WorkspaceModel, first.workspace_id)
            version = session.get(RequirementVersionModel, first.version_id)

        assert second == first
        assert workspace is not None and workspace.created_by == "demo-postgres-owner"
        assert version is not None and version.number == 1
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()

from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from reqai.infrastructure.database import Base
from reqai.infrastructure.database.models import (
    AnalysisModel,
    MembershipModel,
    ProjectModel,
    RequirementModel,
    RequirementVersionModel,
    UserModel,
    WorkspaceModel,
)
from reqai.infrastructure.demo_seed import (
    DEMO_PROJECT_NAME,
    DEMO_REQUIREMENT_STORY,
    DemoSeedError,
    seed_demo_content,
    validate_demo_settings,
)
from reqai.infrastructure.settings import Settings


@pytest.fixture
def session():
    engine = create_engine("sqlite+pysqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as database:
        database.add(
            UserModel(
                id="demo-user",
                email_normalized="demo@example.test",
                created_at=datetime.now(UTC),
            )
        )
        database.commit()
        yield database
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_demo_seed_is_idempotent_and_contains_only_synthetic_data(session: Session) -> None:
    first = seed_demo_content(session, "demo-user")
    session.commit()
    second = seed_demo_content(session, "demo-user")
    session.commit()

    assert second == first
    assert session.scalar(select(func.count()).select_from(WorkspaceModel)) == 1
    assert session.scalar(select(func.count()).select_from(MembershipModel)) == 1
    assert session.scalar(select(func.count()).select_from(ProjectModel)) == 1
    assert session.scalar(select(func.count()).select_from(RequirementModel)) == 1
    assert session.scalar(select(func.count()).select_from(RequirementVersionModel)) == 1
    assert session.scalar(select(func.count()).select_from(AnalysisModel)) == 0

    project = session.get(ProjectModel, first.project_id)
    version = session.get(RequirementVersionModel, first.version_id)
    assert project is not None and project.name == DEMO_PROJECT_NAME
    assert version is not None and version.story == DEMO_REQUIREMENT_STORY
    assert "dados de empresas ou pessoas reais" in project.context
    assert version.context_snapshot == project.context


def test_demo_seed_requires_an_existing_api_identity(session: Session) -> None:
    with pytest.raises(DemoSeedError, match="not registered"):
        seed_demo_content(session, "missing-user")


@pytest.mark.parametrize(
    "settings",
    [
        Settings(_env_file=None, app_env="production", database_url="sqlite+pysqlite://"),
        Settings(_env_file=None, llm_mode="gemini", database_url="sqlite+pysqlite://"),
        Settings(
            _env_file=None,
            app_env="development",
            database_url="postgresql+psycopg://user:pass@remote.example/db",
        ),
    ],
)
def test_demo_seed_rejects_nonlocal_or_real_provider_settings(settings: Settings) -> None:
    with pytest.raises(DemoSeedError):
        validate_demo_settings(settings)


def test_demo_seed_accepts_local_fake_settings() -> None:
    validate_demo_settings(
        Settings(
            _env_file=None,
            app_env="development",
            llm_mode="fake",
            database_url="postgresql+psycopg://user:pass@localhost:5432/reqai",
        )
    )

from datetime import date

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from reqai.application.ports.analysis_repository import AnalysisQuotaExceeded
from reqai.infrastructure.database import Base
from reqai.infrastructure.database.analysis_repository import SqlAlchemyAnalysisRepository
from reqai.infrastructure.database.models import UsageDailyModel


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine, autoflush=False, expire_on_commit=False) as db:
        yield db
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_reservation_inserts_then_increments_before_limit(session: Session) -> None:
    repository = SqlAlchemyAnalysisRepository(session)
    today = date.today()

    with session.begin():
        repository._reserve("global", today, maximum=2)
    with session.begin():
        repository._reserve("global", today, maximum=2)

    reserved = session.scalar(
        select(UsageDailyModel.reserved_calls).where(
            UsageDailyModel.scope_id == "global",
            UsageDailyModel.utc_date == today,
        )
    )
    assert reserved == 2


def test_reservation_rejects_full_scope_without_changing_counter(session: Session) -> None:
    repository = SqlAlchemyAnalysisRepository(session)
    today = date.today()

    with session.begin():
        repository._reserve("global", today, maximum=1)

    with pytest.raises(AnalysisQuotaExceeded), session.begin():
        repository._reserve("global", today, maximum=1)

    reserved = session.scalar(
        select(UsageDailyModel.reserved_calls).where(
            UsageDailyModel.scope_id == "global",
            UsageDailyModel.utc_date == today,
        )
    )
    assert reserved == 1


def test_workspace_limit_rolls_back_global_reservation(session: Session) -> None:
    repository = SqlAlchemyAnalysisRepository(session)
    today = date.today()
    with session.begin():
        session.add(
            UsageDailyModel(
                scope_id="workspace-1",
                utc_date=today,
                reserved_calls=1,
            )
        )

    with pytest.raises(AnalysisQuotaExceeded), session.begin():
        repository._reserve("global", today, maximum=2)
        repository._reserve("workspace-1", today, maximum=1)

    global_reserved = session.scalar(
        select(UsageDailyModel.reserved_calls).where(
            UsageDailyModel.scope_id == "global",
            UsageDailyModel.utc_date == today,
        )
    )
    workspace_reserved = session.scalar(
        select(UsageDailyModel.reserved_calls).where(
            UsageDailyModel.scope_id == "workspace-1",
            UsageDailyModel.utc_date == today,
        )
    )
    assert global_reserved is None
    assert workspace_reserved == 1

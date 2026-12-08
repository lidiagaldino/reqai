import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from reqai.application.ports.analysis_repository import AnalysisQuotaExceeded
from reqai.infrastructure.database.analysis_repository import SqlAlchemyAnalysisRepository
from reqai.infrastructure.database.models import UsageDailyModel

pytestmark = pytest.mark.integration


def test_postgres_quota_upsert_uses_returned_rows_not_rowcount() -> None:
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url or "test" not in database_url.casefold():
        pytest.fail("TEST_DATABASE_URL must point to a disposable PostgreSQL test database")
    if not database_url.startswith("postgresql"):
        pytest.fail("TEST_DATABASE_URL must use PostgreSQL")

    schema = f"reqai_quota_test_{uuid4().hex}"
    engine = create_engine(database_url, connect_args={"options": f"-c search_path={schema}"})
    try:
        with engine.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
        UsageDailyModel.__table__.create(engine)

        today = datetime.now(UTC).date()
        with Session(engine, autoflush=False, expire_on_commit=False) as session:
            repository = SqlAlchemyAnalysisRepository(session)
            with session.begin():
                repository._reserve("global", today, maximum=2)
            with session.begin():
                repository._reserve("global", today, maximum=2)
            with pytest.raises(AnalysisQuotaExceeded), session.begin():
                repository._reserve("global", today, maximum=2)

            tomorrow = today + timedelta(days=1)
            with session.begin():
                session.add(
                    UsageDailyModel(
                        scope_id="workspace-1",
                        utc_date=tomorrow,
                        reserved_calls=1,
                    )
                )
            with pytest.raises(AnalysisQuotaExceeded), session.begin():
                repository._reserve("global", tomorrow, maximum=2)
                repository._reserve("workspace-1", tomorrow, maximum=1)

            with session.begin():
                assert (
                    session.scalar(
                        select(UsageDailyModel.reserved_calls).where(
                            UsageDailyModel.scope_id == "global",
                            UsageDailyModel.utc_date == today,
                        )
                    )
                    == 2
                )
                assert (
                    session.scalar(
                        select(UsageDailyModel.reserved_calls).where(
                            UsageDailyModel.scope_id == "global",
                            UsageDailyModel.utc_date == tomorrow,
                        )
                    )
                    is None
                )
                assert (
                    session.scalar(
                        select(UsageDailyModel.reserved_calls).where(
                            UsageDailyModel.scope_id == "workspace-1",
                            UsageDailyModel.utc_date == tomorrow,
                        )
                    )
                    == 1
                )

        concurrent_scope = str(uuid4())
        start_together = Barrier(2)

        def reserve_concurrently() -> str:
            with Session(engine, autoflush=False, expire_on_commit=False) as session:
                repository = SqlAlchemyAnalysisRepository(session)
                try:
                    with session.begin():
                        start_together.wait(timeout=10)
                        repository._reserve(concurrent_scope, today, maximum=1)
                    return "reserved"
                except AnalysisQuotaExceeded:
                    return "limited"

        with ThreadPoolExecutor(max_workers=2) as executor:
            outcomes = list(executor.map(lambda _: reserve_concurrently(), range(2)))

        assert outcomes.count("reserved") == 1
        assert outcomes.count("limited") == 1
        with Session(engine) as session:
            assert (
                session.scalar(
                    select(UsageDailyModel.reserved_calls).where(
                        UsageDailyModel.scope_id == concurrent_scope,
                        UsageDailyModel.utc_date == today,
                    )
                )
                == 1
            )
    finally:
        with engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        engine.dispose()

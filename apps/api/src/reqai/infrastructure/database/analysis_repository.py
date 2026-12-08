import hashlib
import json
from datetime import UTC, date, datetime
from uuid import uuid4

from sqlalchemy import and_, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from reqai.application.ports.analysis_repository import (
    AnalysisIdempotencyConflict,
    AnalysisNotFound,
    AnalysisQuotaExceeded,
)
from reqai.domain.analysis import (
    AnalysisExecution,
    AnalysisResult,
    AnalysisSnapshot,
    AnalysisStatus,
    PreparedAnalysis,
)
from reqai.domain.workspace import CursorPosition, Page
from reqai.infrastructure.database.models import (
    AnalysisModel,
    MembershipModel,
    ProjectModel,
    RequirementModel,
    RequirementVersionModel,
    UsageDailyModel,
    WorkspaceModel,
)


class SqlAlchemyAnalysisRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_snapshot(
        self, requirement_id: str, version_id: str, user_id: str
    ) -> AnalysisSnapshot:
        row = self._session.execute(
            select(
                RequirementVersionModel,
                ProjectModel.workspace_id,
            )
            .join(RequirementModel, RequirementModel.id == RequirementVersionModel.requirement_id)
            .join(ProjectModel, ProjectModel.id == RequirementModel.project_id)
            .join(WorkspaceModel, WorkspaceModel.id == ProjectModel.workspace_id)
            .join(
                MembershipModel,
                and_(
                    MembershipModel.workspace_id == WorkspaceModel.id,
                    MembershipModel.user_id == user_id,
                ),
            )
            .where(
                RequirementModel.id == requirement_id,
                RequirementVersionModel.id == version_id,
                ProjectModel.deleted_at.is_(None),
            )
        ).first()
        if row is None:
            raise AnalysisNotFound
        version, workspace_id = row
        return AnalysisSnapshot(
            requirement_id=requirement_id,
            workspace_id=workspace_id,
            version_id=version.id,
            version_number=version.number,
            content_hash=version.content_hash,
            title=version.title,
            story=version.story,
            context=version.context_snapshot,
        )

    def prepare(
        self,
        snapshot: AnalysisSnapshot,
        user_id: str,
        idempotency_key: str,
        max_calls_per_day: int,
        provider: str,
        model_id: str,
        prompt_version: str,
        prompt_hash: str,
        schema_version: str,
        schema_hash: str,
        strategy: str,
        is_fake: bool,
    ) -> PreparedAnalysis:
        request_hash = hashlib.sha256(
            json.dumps(
                {"version_id": snapshot.version_id, "content_hash": snapshot.content_hash},
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ).hexdigest()
        now = datetime.now(UTC)
        record: AnalysisModel | None = None
        execute = False
        self._session.rollback()
        try:
            with self._session.begin():
                accessible = self._session.scalar(
                    select(MembershipModel.user_id)
                    .join(WorkspaceModel, WorkspaceModel.id == MembershipModel.workspace_id)
                    .join(ProjectModel, ProjectModel.workspace_id == WorkspaceModel.id)
                    .join(RequirementModel, RequirementModel.project_id == ProjectModel.id)
                    .join(
                        RequirementVersionModel,
                        RequirementVersionModel.requirement_id == RequirementModel.id,
                    )
                    .where(
                        MembershipModel.user_id == user_id,
                        WorkspaceModel.id == snapshot.workspace_id,
                        ProjectModel.deleted_at.is_(None),
                        RequirementModel.id == snapshot.requirement_id,
                        RequirementVersionModel.id == snapshot.version_id,
                    )
                )
                if accessible is None:
                    raise AnalysisNotFound
                record = self._session.scalar(
                    select(AnalysisModel).where(
                        AnalysisModel.requested_by == user_id,
                        AnalysisModel.idempotency_key == idempotency_key,
                    )
                )
                if record is not None:
                    if record.request_hash != request_hash:
                        raise AnalysisIdempotencyConflict
                else:
                    utc_date = now.date()
                    if not is_fake:
                        self._reserve("global", utc_date, max_calls_per_day)
                        self._reserve(snapshot.workspace_id, utc_date, max_calls_per_day)
                    record = AnalysisModel(
                        id=str(uuid4()),
                        requirement_id=snapshot.requirement_id,
                        version_id=snapshot.version_id,
                        requested_by=user_id,
                        idempotency_key=idempotency_key,
                        request_hash=request_hash,
                        status=AnalysisStatus.PROCESSANDO.value,
                        provider=provider,
                        model_id=model_id,
                        prompt_version=prompt_version,
                        prompt_hash=prompt_hash,
                        schema_version=schema_version,
                        schema_hash=schema_hash,
                        strategy=strategy,
                        started_at=now,
                        is_fake=is_fake,
                    )
                    self._session.add(record)
                    self._session.flush()
                    execute = True
        except IntegrityError:
            self._session.rollback()
            record = self._session.scalar(
                select(AnalysisModel).where(
                    AnalysisModel.requested_by == user_id,
                    AnalysisModel.idempotency_key == idempotency_key,
                )
            )
            if record is None:
                raise
            if record.request_hash != request_hash:
                raise AnalysisIdempotencyConflict from None
        if record is None:
            raise RuntimeError("Analysis reservation did not create a record.")
        return PreparedAnalysis(analysis=self._to_domain(record), should_execute=execute)

    def _reserve(self, scope_id: str, utc_date: date, maximum: int) -> None:
        dialect = self._session.get_bind().dialect.name
        if dialect == "postgresql":
            insert = pg_insert
        elif dialect == "sqlite":
            insert = sqlite_insert
        else:
            raise RuntimeError("Atomic analysis quota requires PostgreSQL or SQLite.")
        statement = insert(UsageDailyModel).values(
            scope_id=scope_id,
            utc_date=utc_date,
            reserved_calls=1,
        )
        statement = statement.on_conflict_do_update(
            index_elements=[UsageDailyModel.scope_id, UsageDailyModel.utc_date],
            set_={"reserved_calls": UsageDailyModel.reserved_calls + 1},
            where=UsageDailyModel.reserved_calls < maximum,
        ).returning(UsageDailyModel.scope_id)
        result = self._session.execute(statement)
        # INSERT/UPSERT rowcount is driver-dependent. RETURNING emits one row
        # when a reservation was inserted or incremented, and none when the
        # ON CONFLICT predicate rejects an already exhausted quota.
        if result.scalar_one_or_none() is None:
            raise AnalysisQuotaExceeded

    def complete(
        self,
        analysis_id: str,
        result: dict[str, object],
        tokens_in: int | None,
        tokens_out: int | None,
        latency_ms: int,
        provider: str,
        model_id: str,
    ) -> None:
        with self._session.begin():
            record = self._session.get(AnalysisModel, analysis_id)
            if record is None:
                raise AnalysisNotFound
            record.status = AnalysisStatus.CONCLUIDA.value
            record.result = result
            record.error_code = None
            record.error_message = None
            record.provider = provider[:32]
            record.model_id = model_id[:128]
            record.tokens_in = tokens_in
            record.tokens_out = tokens_out
            record.latency_ms = latency_ms
            record.finished_at = datetime.now(UTC)

    def fail(
        self,
        analysis_id: str,
        error_code: str,
        error_message: str,
        latency_ms: int,
    ) -> None:
        with self._session.begin():
            record = self._session.get(AnalysisModel, analysis_id)
            if record is None:
                raise AnalysisNotFound
            record.status = AnalysisStatus.FALHA.value
            record.result = None
            record.error_code = error_code[:64]
            record.error_message = error_message[:500]
            record.latency_ms = latency_ms
            record.finished_at = datetime.now(UTC)

    def get(self, analysis_id: str, user_id: str) -> AnalysisExecution:
        record = self._authorized_query(user_id).where(AnalysisModel.id == analysis_id).first()
        if record is None:
            raise AnalysisNotFound
        return self._to_domain(record)

    def list_for_requirement(
        self,
        requirement_id: str,
        user_id: str,
        version_id: str | None,
        limit: int,
        cursor: CursorPosition | None,
    ) -> Page[AnalysisExecution]:
        accessible_requirement = self._session.scalar(
            select(RequirementModel.id)
            .join(ProjectModel, ProjectModel.id == RequirementModel.project_id)
            .join(WorkspaceModel, WorkspaceModel.id == ProjectModel.workspace_id)
            .join(
                MembershipModel,
                and_(
                    MembershipModel.workspace_id == WorkspaceModel.id,
                    MembershipModel.user_id == user_id,
                ),
            )
            .where(
                RequirementModel.id == requirement_id,
                ProjectModel.deleted_at.is_(None),
            )
        )
        if accessible_requirement is None:
            raise AnalysisNotFound
        statement = self._authorized_query(user_id).where(
            AnalysisModel.requirement_id == requirement_id
        )
        if version_id:
            statement = statement.where(AnalysisModel.version_id == version_id)
        if cursor:
            statement = statement.where(
                or_(
                    AnalysisModel.started_at < cursor.created_at,
                    and_(
                        AnalysisModel.started_at == cursor.created_at,
                        AnalysisModel.id < cursor.id,
                    ),
                )
            )
        statement = statement.order_by(
            AnalysisModel.started_at.desc(), AnalysisModel.id.desc()
        )
        rows = statement.limit(limit + 1).all()
        has_more = len(rows) > limit
        items = [self._to_domain(row) for row in rows[:limit]]
        next_cursor = None
        if has_more and items:
            last = items[-1]
            next_cursor = CursorPosition(created_at=last.started_at, id=last.id)
        return Page(items=items, next_cursor=next_cursor)

    def _authorized_query(self, user_id: str):
        return (
            self._session.query(AnalysisModel)
            .join(RequirementModel, RequirementModel.id == AnalysisModel.requirement_id)
            .join(ProjectModel, ProjectModel.id == RequirementModel.project_id)
            .join(WorkspaceModel, WorkspaceModel.id == ProjectModel.workspace_id)
            .join(
                MembershipModel,
                and_(
                    MembershipModel.workspace_id == WorkspaceModel.id,
                    MembershipModel.user_id == user_id,
                ),
            )
            .filter(ProjectModel.deleted_at.is_(None))
        )

    @staticmethod
    def _to_domain(record: AnalysisModel) -> AnalysisExecution:
        result = AnalysisResult.model_validate(record.result) if record.result is not None else None
        started_at = record.started_at
        if started_at.tzinfo is None:
            started_at = started_at.replace(tzinfo=UTC)
        finished_at = record.finished_at
        if finished_at is not None and finished_at.tzinfo is None:
            finished_at = finished_at.replace(tzinfo=UTC)
        return AnalysisExecution(
            id=record.id,
            requirement_id=record.requirement_id,
            version_id=record.version_id,
            requested_by=record.requested_by,
            status=AnalysisStatus(record.status),
            result=result,
            error_code=record.error_code,
            error_message=record.error_message,
            provider=record.provider,
            model_id=record.model_id,
            prompt_version=record.prompt_version,
            schema_version=record.schema_version,
            strategy=record.strategy,
            tokens_in=record.tokens_in,
            tokens_out=record.tokens_out,
            latency_ms=record.latency_ms,
            started_at=started_at,
            finished_at=finished_at,
            is_fake=record.is_fake,
        )

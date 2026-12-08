import argparse
import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from reqai.infrastructure.database import make_engine, make_session_factory
from reqai.infrastructure.database.models import (
    MembershipModel,
    ProjectModel,
    RequirementModel,
    RequirementVersionModel,
    UserModel,
    WorkspaceModel,
)
from reqai.infrastructure.settings import Settings, get_settings

DEMO_WORKSPACE_NAME = "Demo — CNPJ Alfanumérico"
DEMO_PROJECT_NAME = "CNPJ Alfanumérico"
DEMO_PROJECT_CONTEXT = (
    "Projeto inteiramente sintético para demonstrar a adaptação de um sistema de cadastro. "
    "O formato de CNPJ tem 14 posições: as 12 primeiras são alfanuméricas e as duas finais "
    "são dígitos verificadores numéricos. Inscrições numéricas já existentes continuam "
    "aceitas. Não usar dados de empresas ou pessoas reais. Esta história não especifica o "
    "algoritmo dos dígitos verificadores."
)
DEMO_REQUIREMENT_TITLE = "Cadastrar pessoa jurídica pelo CNPJ"
DEMO_REQUIREMENT_STORY = (
    "Como analista fiscal, quero cadastrar uma pessoa jurídica pelo CNPJ para vincular "
    "seus documentos no sistema."
)
DEMO_NAMESPACE = NAMESPACE_URL


class DemoSeedError(ValueError):
    pass


@dataclass(frozen=True)
class DemoSeedResult:
    workspace_id: str
    project_id: str
    requirement_id: str
    version_id: str


def _stable_id(actor_id: str, resource: str) -> str:
    return str(uuid5(DEMO_NAMESPACE, f"reqai:demo:{actor_id}:{resource}"))


def _content_hash(title: str, story: str, context: str) -> str:
    content = json.dumps(
        {"context_snapshot": context, "story": story, "title": title},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def seed_demo_content(session: Session, actor_id: str) -> DemoSeedResult:
    user = session.get(UserModel, actor_id)
    if user is None:
        raise DemoSeedError(
            "The signed-in user is not registered in the API yet. "
            "Sign in and open the workspace area first."
        )

    workspace_id = _stable_id(actor_id, "workspace")
    project_id = _stable_id(actor_id, "project")
    requirement_id = _stable_id(actor_id, "requirement")
    version_id = _stable_id(actor_id, "version")
    created_at = datetime.now(UTC)

    workspace = session.get(WorkspaceModel, workspace_id)
    if workspace is None:
        workspace = WorkspaceModel(
            id=workspace_id,
            name=DEMO_WORKSPACE_NAME,
            created_by=actor_id,
            created_at=created_at,
        )
        session.add(workspace)
        session.flush()
        session.add(
            MembershipModel(
                workspace_id=workspace_id,
                user_id=actor_id,
                role="OWNER",
                created_at=created_at,
            )
        )
        session.flush()
    else:
        membership = session.get(MembershipModel, (workspace_id, actor_id))
        if (
            workspace.created_by != actor_id
            or workspace.name != DEMO_WORKSPACE_NAME
            or membership is None
            or membership.role != "OWNER"
        ):
            raise DemoSeedError("The existing demo workspace does not match this signed-in owner.")

    project = session.get(ProjectModel, project_id)
    if project is None:
        project = ProjectModel(
            id=project_id,
            workspace_id=workspace_id,
            name=DEMO_PROJECT_NAME,
            context=DEMO_PROJECT_CONTEXT,
            revision=1,
            created_by=actor_id,
            created_at=created_at,
        )
        session.add(project)
        session.flush()
    elif (
        project.workspace_id != workspace_id
        or project.name != DEMO_PROJECT_NAME
        or project.context != DEMO_PROJECT_CONTEXT
        or project.created_by != actor_id
    ):
        raise DemoSeedError("The existing demo project differs from the synthetic fixture.")

    requirement = session.get(RequirementModel, requirement_id)
    version = session.get(RequirementVersionModel, version_id)
    expected_hash = _content_hash(
        DEMO_REQUIREMENT_TITLE,
        DEMO_REQUIREMENT_STORY,
        DEMO_PROJECT_CONTEXT,
    )
    if requirement is None and version is None:
        requirement = RequirementModel(
            id=requirement_id,
            project_id=project_id,
            current_version_id=version_id,
            revision=1,
            created_by=actor_id,
            created_at=created_at,
        )
        session.add(requirement)
        session.flush()
        session.add(
            RequirementVersionModel(
                id=version_id,
                requirement_id=requirement_id,
                number=1,
                title=DEMO_REQUIREMENT_TITLE,
                story=DEMO_REQUIREMENT_STORY,
                context_snapshot=DEMO_PROJECT_CONTEXT,
                content_hash=expected_hash,
                created_by=actor_id,
                created_at=created_at,
            )
        )
        session.flush()
    elif requirement is None or version is None:
        raise DemoSeedError("The existing demo requirement is incomplete; no data was changed.")
    elif (
        requirement.project_id != project_id
        or requirement.current_version_id != version_id
        or requirement.revision != 1
        or version.requirement_id != requirement_id
        or version.number != 1
        or version.title != DEMO_REQUIREMENT_TITLE
        or version.story != DEMO_REQUIREMENT_STORY
        or version.context_snapshot != DEMO_PROJECT_CONTEXT
        or version.content_hash != expected_hash
        or version.created_by != actor_id
    ):
        raise DemoSeedError(
            "The existing demo requirement differs from the synthetic fixture; no data was changed."
        )

    return DemoSeedResult(workspace_id, project_id, requirement_id, version_id)


def validate_demo_settings(settings: Settings) -> None:
    if settings.app_env.casefold() not in {"development", "test"}:
        raise DemoSeedError("The demo seed is available only in development or test environments.")
    if settings.llm_mode != "fake":
        raise DemoSeedError("Set LLM_MODE=fake before preparing the demo data.")
    database_url = make_url(settings.database_url)
    if database_url.get_backend_name() != "sqlite" and database_url.host not in {
        "localhost",
        "127.0.0.1",
        "::1",
        "postgres",
    }:
        raise DemoSeedError("The demo seed can connect only to a local development database.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare synthetic CNPJ Alfanumérico demo data.")
    parser.add_argument("--email", required=True, help="Email of the already registered local user")
    args = parser.parse_args()

    settings = get_settings()
    validate_demo_settings(settings)
    engine = make_engine(settings.database_url)
    try:
        factory = make_session_factory(engine)
        with factory.begin() as session:
            normalized_email = args.email.strip().casefold()
            actor_id = session.scalar(
                select(UserModel.id).where(UserModel.email_normalized == normalized_email)
            )
            if actor_id is None:
                raise DemoSeedError(
                    "The signed-in user is not registered in the API yet. "
                    "Sign in and open the workspace area first."
                )
            result = seed_demo_content(session, actor_id)
        print(
            "Synthetic demo ready: "
            f"workspace_id={result.workspace_id} "
            f"project_id={result.project_id} "
            f"requirement_id={result.requirement_id}"
        )
    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        main()
    except DemoSeedError as exc:
        raise SystemExit(str(exc)) from None

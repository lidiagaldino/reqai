from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from reqai.api.dependencies import get_session
from reqai.infrastructure.database import Base
from reqai.infrastructure.database.models import (
    ProjectModel,
    RequirementModel,
    RequirementVersionModel,
)
from reqai.infrastructure.settings import Settings
from reqai.main import create_app

TEST_SECRET = "projects-unit-test-signing-secret-long-enough"
ISSUER = "https://reqai-test.supabase.co/auth/v1"


@pytest.fixture
def client():
    database_url = "sqlite+pysqlite://"
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    settings = Settings(
        _env_file=None,
        database_url=database_url,
        supabase_jwt_issuer=ISSUER,
        supabase_jwt_audience="authenticated",
        supabase_jwt_algorithms="HS256",
        supabase_jwt_secret=TEST_SECRET,
    )
    app = create_app(settings)
    app.state.test_session_factory = factory

    def override_session():
        with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(engine)
    engine.dispose()


def headers(subject: str, email: str) -> dict[str, str]:
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": subject,
            "email": email,
            "iss": ISSUER,
            "aud": "authenticated",
            "iat": now,
            "exp": now + timedelta(minutes=5),
        },
        TEST_SECRET,
        algorithm="HS256",
    )
    return {"Authorization": f"Bearer {token}"}


def create_workspace(client: TestClient, subject: str, email: str) -> dict:
    response = client.post(
        "/v1/workspaces",
        headers=headers(subject, email),
        json={"name": "Produto"},
    )
    assert response.status_code == 201, response.text
    return response.json()


def create_project(client: TestClient, workspace_id: str, auth: dict[str, str]) -> dict:
    response = client.post(
        f"/v1/workspaces/{workspace_id}/projects",
        headers=auth,
        json={"name": "Pagamentos", "context": "Checkout inicial"},
    )
    assert response.status_code == 201, response.text
    return response.json()


def create_requirement(
    client: TestClient, project_id: str, auth: dict[str, str], title: str, story: str
) -> dict:
    response = client.post(
        f"/v1/projects/{project_id}/requirements",
        headers=auth,
        json={"title": title, "story": story},
    )
    assert response.status_code == 201, response.text
    return response.json()


def add_member(client: TestClient, workspace_id: str, owner: dict[str, str]) -> dict[str, str]:
    member = headers("member-1", "member@example.com")
    assert client.get("/v1/me", headers=member).status_code == 200
    assert client.post(
        f"/v1/workspaces/{workspace_id}/members",
        headers=owner,
        json={"email": "member@example.com"},
    ).status_code == 201
    return member


def test_project_crud_revision_and_workspace_isolation(client: TestClient) -> None:
    owner = headers("owner-1", "owner@example.com")
    outsider = headers("outsider-1", "outsider@example.com")
    workspace = create_workspace(client, "owner-1", "owner@example.com")
    project = create_project(client, workspace["id"], owner)
    project_id = project["id"]

    assert project["revision"] == 1
    assert project["context"] == "Checkout inicial"
    assert client.get(
        f"/v1/workspaces/{workspace['id']}/projects", headers=owner
    ).json()["items"][0]["id"] == project_id
    assert client.get(f"/v1/projects/{project_id}", headers=owner).json()["name"] == "Pagamentos"

    updated = client.patch(
        f"/v1/projects/{project_id}",
        headers=owner,
        json={"name": "Checkout", "context": "Checkout recorrente", "revision": 1},
    )
    assert updated.status_code == 200
    assert updated.json()["revision"] == 2
    assert updated.json()["context"] == "Checkout recorrente"

    stale = client.patch(
        f"/v1/projects/{project_id}",
        headers=owner,
        json={"name": "Obsoleto", "context": "Contexto", "revision": 1},
    )
    assert stale.status_code == 409
    assert client.get(f"/v1/projects/{project_id}", headers=outsider).status_code == 404
    assert client.patch(
        f"/v1/projects/{project_id}",
        headers=outsider,
        json={"name": "Invasão", "context": "Contexto", "revision": 2},
    ).status_code == 404
    assert client.get(
        f"/v1/workspaces/{workspace['id']}/projects", headers=outsider
    ).status_code == 404


def test_project_delete_hides_project_and_preserves_requirement_history(
    client: TestClient,
) -> None:
    owner = headers("owner-1", "owner@example.com")
    outsider = headers("outsider-1", "outsider@example.com")
    workspace = create_workspace(client, "owner-1", "owner@example.com")
    member = add_member(client, workspace["id"], owner)
    project = create_project(client, workspace["id"], owner)
    requirement = create_requirement(
        client, project["id"], owner, "Acesso", "Como pessoa, quero entrar."
    )

    assert client.delete(f"/v1/projects/{project['id']}", headers=outsider).status_code == 404
    assert client.delete(f"/v1/projects/{project['id']}", headers=member).status_code == 403
    deleted = client.delete(f"/v1/projects/{project['id']}", headers=owner)
    assert deleted.status_code == 204
    assert client.get(
        f"/v1/workspaces/{workspace['id']}/projects", headers=owner
    ).json()["items"] == []
    assert client.get(f"/v1/projects/{project['id']}", headers=owner).status_code == 404
    assert client.get(
        f"/v1/requirements/{requirement['id']}", headers=owner
    ).status_code == 404
    assert client.get(
        f"/v1/requirements/{requirement['id']}/versions", headers=owner
    ).status_code == 404

    with client.app.state.test_session_factory() as session:
        persisted_project = session.get(ProjectModel, project["id"])
        requirements = session.scalars(
            select(RequirementModel).where(RequirementModel.project_id == project["id"])
        ).all()
        versions = session.scalars(
            select(RequirementVersionModel).where(
                RequirementVersionModel.requirement_id == requirement["id"]
            )
        ).all()
    assert persisted_project is not None and persisted_project.deleted_at is not None
    assert len(requirements) == 1
    assert len(versions) == 1


def test_requirement_versions_are_immutable_and_capture_business_context(
    client: TestClient,
) -> None:
    owner = headers("owner-1", "owner@example.com")
    member = headers("member-1", "member@example.com")
    workspace = create_workspace(client, "owner-1", "owner@example.com")
    member = add_member(client, workspace["id"], owner)
    project = create_project(client, workspace["id"], owner)
    requirement = create_requirement(
        client,
        project["id"],
        member,
        "Pagamento",  # MEMBER has the same project/story write permissions as OWNER.
        "Como cliente, quero pagar por cartão.",
    )
    requirement_id = requirement["id"]
    first = requirement["current_version"]
    assert requirement["state"] == "DRAFT"
    assert requirement["revision"] == 1
    assert first["number"] == 1
    assert first["context_snapshot"] == "Checkout inicial"
    assert first["author_email"] == "member@example.com"

    unchanged = client.put(
        f"/v1/requirements/{requirement_id}",
        headers=member,
        json={
            "title": first["title"],
            "story": first["story"],
            "base_version_id": first["id"],
            "revision": 1,
        },
    )
    assert unchanged.status_code == 200
    assert unchanged.json()["revision"] == 1

    second_response = client.put(
        f"/v1/requirements/{requirement_id}",
        headers=member,
        json={
            "title": "Pagamento com cartão",
            "story": first["story"],
            "base_version_id": first["id"],
            "revision": 1,
        },
    )
    assert second_response.status_code == 200, second_response.text
    second = second_response.json()["current_version"]
    assert second["number"] == 2
    assert second["created_by"] == "member-1"
    assert second["content_hash"] != first["content_hash"]

    project_update = client.patch(
        f"/v1/projects/{project['id']}",
        headers=owner,
        json={"name": project["name"], "context": "Regra antifraude", "revision": 1},
    )
    assert project_update.status_code == 200
    third_response = client.put(
        f"/v1/requirements/{requirement_id}",
        headers=member,
        json={
            "title": second["title"],
            "story": second["story"],
            "base_version_id": second["id"],
            "revision": 2,
        },
    )
    assert third_response.status_code == 200, third_response.text
    assert third_response.json()["revision"] == 3
    assert third_response.json()["current_version"]["context_snapshot"] == "Regra antifraude"

    history = client.get(f"/v1/requirements/{requirement_id}/versions", headers=member)
    assert history.status_code == 200
    versions = history.json()["items"]
    assert [version["number"] for version in versions] == [1, 2, 3]
    assert versions[0]["title"] == "Pagamento"
    assert versions[0]["context_snapshot"] == "Checkout inicial"
    assert versions[1]["context_snapshot"] == "Checkout inicial"
    assert versions[2]["context_snapshot"] == "Regra antifraude"

    stale = client.put(
        f"/v1/requirements/{requirement_id}",
        headers=member,
        json={
            "title": "Versão obsoleta",
            "story": second["story"],
            "base_version_id": second["id"],
            "revision": 2,
        },
    )
    assert stale.status_code == 409
    assert client.get(
        f"/v1/requirements/{requirement_id}", headers=member
    ).json()["revision"] == 3


def test_requirement_search_state_pagination_and_tenant_boundaries(client: TestClient) -> None:
    owner = headers("owner-1", "owner@example.com")
    outsider = headers("outsider-1", "outsider@example.com")
    workspace = create_workspace(client, "owner-1", "owner@example.com")
    project = create_project(client, workspace["id"], owner)
    first = create_requirement(
        client, project["id"], owner, "Acesso seguro", "Usuário entra com senha."
    )
    create_requirement(client, project["id"], owner, "Compra", "Cliente finaliza pedido.")
    create_requirement(client, project["id"], owner, "Acesso por código", "Usuário recebe código.")

    response = client.get(
        f"/v1/projects/{project['id']}/requirements",
        params={"q": "acesso", "state": "DRAFT", "limit": 1},
        headers=owner,
    )
    assert response.status_code == 200
    first_page = response.json()
    assert len(first_page["items"]) == 1
    assert first_page["items"][0]["title"] == "Acesso seguro"
    assert first_page["next_cursor"]

    next_page = client.get(
        f"/v1/projects/{project['id']}/requirements",
        params={"q": "acesso", "state": "DRAFT", "limit": 1, "cursor": first_page["next_cursor"]},
        headers=owner,
    )
    assert next_page.status_code == 200
    assert next_page.json()["items"][0]["title"] == "Acesso por código"
    assert next_page.json()["next_cursor"] is None
    assert client.get(
        f"/v1/projects/{project['id']}/requirements?state=ANALYZED", headers=owner
    ).status_code == 422
    assert client.get(
        f"/v1/projects/{project['id']}/requirements?limit=101", headers=owner
    ).status_code == 422

    other_workspace = create_workspace(client, "outsider-1", "outsider@example.com")
    other_project = create_project(client, other_workspace["id"], outsider)
    other_requirement = create_requirement(
        client, other_project["id"], outsider, "Privado", "História isolada."
    )
    assert client.get(f"/v1/projects/{project['id']}", headers=outsider).status_code == 404
    assert client.get(f"/v1/requirements/{first['id']}", headers=outsider).status_code == 404
    assert client.get(
        f"/v1/requirements/{first['id']}/versions", headers=outsider
    ).status_code == 404
    assert client.get(
        f"/v1/requirements/{other_requirement['id']}", headers=owner
    ).status_code == 404


def test_invalid_project_and_story_inputs_are_rejected(client: TestClient) -> None:
    owner = headers("owner-1", "owner@example.com")
    workspace = create_workspace(client, "owner-1", "owner@example.com")
    invalid_project = client.post(
        f"/v1/workspaces/{workspace['id']}/projects",
        headers=owner,
        json={"name": "   ", "context": "Contexto"},
    )
    assert invalid_project.status_code == 422
    project = create_project(client, workspace["id"], owner)
    assert client.post(
        f"/v1/projects/{project['id']}/requirements",
        headers=owner,
        json={"title": "   ", "story": "Texto"},
    ).status_code == 422

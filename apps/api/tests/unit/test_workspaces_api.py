from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from reqai.api.dependencies import get_session
from reqai.infrastructure.database import Base
from reqai.infrastructure.settings import Settings
from reqai.main import create_app

TEST_SECRET = "workspace-unit-test-signing-secret-long-enough"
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


def create_workspace(client: TestClient, subject: str, email: str, name: str) -> dict:
    response = client.post(
        "/v1/workspaces",
        headers=headers(subject, email),
        json={"name": name},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_create_workspace_adds_owner_and_rejects_blank_name(client: TestClient) -> None:
    owner_headers = headers("owner-1", "owner@example.com")

    invalid = client.post("/v1/workspaces", headers=owner_headers, json={"name": "   "})
    assert invalid.status_code == 422

    created = client.post("/v1/workspaces", headers=owner_headers, json={"name": "  Produto  "})
    assert created.status_code == 201
    workspace = created.json()
    assert workspace["name"] == "Produto"
    assert workspace["role"] == "OWNER"

    members = client.get(
        f"/v1/workspaces/{workspace['id']}/members",
        headers=owner_headers,
    )
    assert members.status_code == 200
    assert len(members.json()["items"]) == 1
    assert members.json()["items"][0]["user_id"] == "owner-1"
    assert members.json()["items"][0]["email"] == "owner@example.com"
    assert members.json()["items"][0]["role"] == "OWNER"


def test_workspace_membership_isolation_roles_and_member_lifecycle(client: TestClient) -> None:
    owner = headers("owner-1", "owner@example.com")
    member = headers("member-1", "member@example.com")
    outsider = headers("outsider-1", "outsider@example.com")
    workspace = create_workspace(client, "owner-1", "owner@example.com", "Produto")
    other_workspace = create_workspace(client, "member-1", "member@example.com", "Pessoal")
    workspace_id = workspace["id"]
    other_id = other_workspace["id"]

    owner_list = client.get("/v1/workspaces", headers=owner).json()["items"]
    assert [item["id"] for item in owner_list] == [workspace_id]
    assert client.get(
        f"/v1/workspaces/{other_id}/members", headers=owner
    ).status_code == 404

    added = client.post(
        f"/v1/workspaces/{workspace_id}/members",
        headers=owner,
        json={"email": " MEMBER@EXAMPLE.COM "},
    )
    assert added.status_code == 201
    assert added.json()["role"] == "MEMBER"

    duplicated = client.post(
        f"/v1/workspaces/{workspace_id}/members",
        headers=owner,
        json={"email": "member@example.com"},
    )
    assert duplicated.status_code == 409

    member_list = client.get("/v1/workspaces", headers=member).json()["items"]
    assert {item["id"] for item in member_list} == {workspace_id, other_id}
    assert next(item for item in member_list if item["id"] == workspace_id)["role"] == "MEMBER"
    assert client.get(f"/v1/workspaces/{workspace_id}/members", headers=member).status_code == 200
    assert client.patch(
        f"/v1/workspaces/{workspace_id}", headers=member, json={"name": "Alterado"}
    ).status_code == 403
    assert client.post(
        f"/v1/workspaces/{workspace_id}/members",
        headers=member,
        json={"email": "outsider@example.com"},
    ).status_code == 403

    updated = client.patch(
        f"/v1/workspaces/{workspace_id}", headers=owner, json={"name": "Nome atualizado"}
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Nome atualizado"

    assert client.get(f"/v1/workspaces/{workspace_id}/members", headers=outsider).status_code == 404
    assert client.patch(
        f"/v1/workspaces/{workspace_id}", headers=outsider, json={"name": "Invasão"}
    ).status_code == 404

    assert client.delete(
        f"/v1/workspaces/{workspace_id}/members/member-1", headers=member
    ).status_code == 403
    removed = client.delete(
        f"/v1/workspaces/{workspace_id}/members/member-1", headers=owner
    )
    assert removed.status_code == 204
    remaining = client.get(f"/v1/workspaces/{workspace_id}/members", headers=owner)
    assert [item["user_id"] for item in remaining.json()["items"]] == ["owner-1"]


def test_unregistered_email_and_last_owner_are_rejected_generically(client: TestClient) -> None:
    owner = headers("owner-1", "owner@example.com")
    workspace = create_workspace(client, "owner-1", "owner@example.com", "Produto")
    workspace_id = workspace["id"]

    unavailable = client.post(
        f"/v1/workspaces/{workspace_id}/members",
        headers=owner,
        json={"email": "not-registered@example.com"},
    )
    assert unavailable.status_code == 404
    assert unavailable.json()["error"]["message"] == "Unable to add this member."
    assert "not-registered@example.com" not in unavailable.text

    last_owner = client.delete(
        f"/v1/workspaces/{workspace_id}/members/owner-1",
        headers=owner,
    )
    assert last_owner.status_code == 409
    members = client.get(f"/v1/workspaces/{workspace_id}/members", headers=owner)
    assert [item["role"] for item in members.json()["items"]] == ["OWNER"]


def test_every_workspace_route_requires_verified_identity(client: TestClient) -> None:
    assert client.get("/v1/workspaces").status_code == 401
    assert client.post("/v1/workspaces", json={"name": "Produto"}).status_code == 401


def test_workspace_list_uses_cursor_and_bounds_page_size(client: TestClient) -> None:
    owner = headers("owner-1", "owner@example.com")
    created_ids = {
        create_workspace(client, "owner-1", "owner@example.com", name)["id"]
        for name in ("Um", "Dois", "Três")
    }

    first = client.get("/v1/workspaces?limit=2", headers=owner)
    assert first.status_code == 200
    first_page = first.json()
    assert len(first_page["items"]) == 2
    assert first_page["next_cursor"]

    second = client.get(
        "/v1/workspaces",
        params={"limit": 2, "cursor": first_page["next_cursor"]},
        headers=owner,
    )
    assert second.status_code == 200
    assert second.json()["next_cursor"] is None
    assert {item["id"] for item in first_page["items"] + second.json()["items"]} == created_ids

    assert client.get("/v1/workspaces?limit=101", headers=owner).status_code == 422
    assert client.get("/v1/workspaces?cursor=invalid", headers=owner).status_code == 422


def test_member_listing_uses_stable_cursor(client: TestClient) -> None:
    owner = headers("owner-1", "owner@example.com")
    member = headers("member-1", "member@example.com")
    workspace = create_workspace(client, "owner-1", "owner@example.com", "Produto")
    assert client.get("/v1/me", headers=member).status_code == 200
    assert client.post(
        f"/v1/workspaces/{workspace['id']}/members",
        headers=owner,
        json={"email": "member@example.com"},
    ).status_code == 201

    first = client.get(
        f"/v1/workspaces/{workspace['id']}/members?limit=1",
        headers=owner,
    ).json()
    assert len(first["items"]) == 1
    assert first["next_cursor"]
    second = client.get(
        f"/v1/workspaces/{workspace['id']}/members",
        params={"limit": 1, "cursor": first["next_cursor"]},
        headers=owner,
    ).json()
    assert second["next_cursor"] is None
    assert {first["items"][0]["user_id"], second["items"][0]["user_id"]} == {
        "owner-1",
        "member-1",
    }

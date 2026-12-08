from datetime import UTC, datetime, timedelta

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from reqai.api.dependencies import get_session
from reqai.infrastructure.database import Base
from reqai.infrastructure.llm.structured_fake_provider import DeterministicAnalysisProvider
from reqai.infrastructure.settings import Settings
from reqai.main import create_app

TEST_SECRET = "journey-tests-signing-secret-long-enough"
ISSUER = "https://reqai-journey-test.supabase.co/auth/v1"


def create_client() -> tuple[TestClient, Engine]:
    database_url = "sqlite+pysqlite://"
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    app = create_app(
        Settings(
            _env_file=None,
            database_url=database_url,
            supabase_jwt_issuer=ISSUER,
            supabase_jwt_audience="authenticated",
            supabase_jwt_algorithms="HS256",
            supabase_jwt_secret=TEST_SECRET,
            llm_mode="fake",
        )
    )

    def override_session():
        with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    return TestClient(app), engine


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


class RecordingFakeProvider(DeterministicAnalysisProvider):
    def __init__(self) -> None:
        self.calls = 0
        self.messages: list[str] = []

    async def generate(self, messages, schema, config):
        self.calls += 1
        self.messages.extend(message.content for message in messages)
        return await super().generate(messages, schema, config)


def test_shared_member_analysis_refinement_history_and_tenant_isolation() -> None:
    client, engine = create_client()
    client.__enter__()
    provider = RecordingFakeProvider()
    client.app.state.analysis_llm_provider = provider
    owner = headers("owner-a", "owner-a@example.test")
    member = headers("member-b", "member-b@example.test")
    outsider = headers("outsider-c", "outsider-c@example.test")

    try:
        workspace_response = client.post("/v1/workspaces", headers=owner, json={"name": "Produto"})
        assert workspace_response.status_code == 201
        workspace_id = workspace_response.json()["id"]

        assert client.get("/v1/me", headers=member).status_code == 200
        added_member = client.post(
            f"/v1/workspaces/{workspace_id}/members",
            headers=owner,
            json={"email": "member-b@example.test"},
        )
        assert added_member.status_code == 201
        assert added_member.json()["role"] == "MEMBER"
        assert client.get("/v1/me", headers=outsider).status_code == 200

        project_response = client.post(
            f"/v1/workspaces/{workspace_id}/projects",
            headers=owner,
            json={
                "name": "CNPJ Alfanumérico",
                "context": "Fixture sintética sem identificadores reais.",
            },
        )
        assert project_response.status_code == 201
        project_id = project_response.json()["id"]
        requirement_response = client.post(
            f"/v1/projects/{project_id}/requirements",
            headers=owner,
            json={
                "title": "Cadastrar pessoa jurídica",
                "story": "Como analista, quero cadastrar uma empresa pelo CNPJ.",
            },
        )
        assert requirement_response.status_code == 201
        requirement = requirement_response.json()
        requirement_id = requirement["id"]
        first_version = requirement["current_version"]

        assert client.get(f"/v1/projects/{project_id}", headers=member).status_code == 200
        assert (
            client.get(f"/v1/requirements/{requirement_id}", headers=member).json()[
                "current_version"
            ]["id"]
            == first_version["id"]
        )

        analysis_path = f"/v1/requirements/{requirement_id}/analyses"
        first_analysis_response = client.post(
            analysis_path,
            headers={**member, "Idempotency-Key": "journey-analysis-0001"},
            json={"version_id": first_version["id"]},
        )
        assert first_analysis_response.status_code == 201
        first_analysis = first_analysis_response.json()
        assert first_analysis["status"] == "CONCLUIDA"
        assert first_analysis["is_fake"] is True
        assert first_analysis["version_id"] == first_version["id"]

        refined_story = (
            "Como analista, quero cadastrar CNPJ com 14 posições e preservar letras e números, "
            "mantendo o cadastro de CNPJs numéricos existentes."
        )
        refined = client.put(
            f"/v1/requirements/{requirement_id}",
            headers=member,
            json={
                "title": "Cadastrar pessoa jurídica pelo CNPJ",
                "story": refined_story,
                "base_version_id": first_version["id"],
                "revision": 1,
            },
        )
        assert refined.status_code == 200
        second_version = refined.json()["current_version"]
        assert refined.json()["revision"] == 2
        assert second_version["number"] == 2
        assert second_version["created_by"] == "member-b"

        second_analysis_response = client.post(
            analysis_path,
            headers={**member, "Idempotency-Key": "journey-analysis-0002"},
            json={"version_id": second_version["id"]},
        )
        assert second_analysis_response.status_code == 201
        second_analysis = second_analysis_response.json()
        assert second_analysis["version_id"] == second_version["id"]
        assert provider.calls == 2
        assert all("member-b@example.test" not in content for content in provider.messages)

        old_snapshot = client.get(
            f"/v1/requirements/{requirement_id}/versions", headers=owner
        ).json()["items"]
        assert [item["number"] for item in old_snapshot] == [1, 2]
        assert old_snapshot[0]["story"] == first_version["story"]
        history = client.get(analysis_path, headers=owner)
        assert [item["version_id"] for item in history.json()["items"]] == [
            second_version["id"],
            first_version["id"],
        ]
        assert client.get(f"/v1/analyses/{first_analysis['id']}", headers=member).status_code == 200
        assert client.get(f"/v1/analyses/{second_analysis['id']}", headers=owner).status_code == 200

        outsider_paths = [
            f"/v1/workspaces/{workspace_id}/members",
            f"/v1/workspaces/{workspace_id}/projects",
            f"/v1/projects/{project_id}",
            f"/v1/projects/{project_id}/requirements",
            f"/v1/requirements/{requirement_id}",
            f"/v1/requirements/{requirement_id}/versions",
            analysis_path,
            f"/v1/analyses/{first_analysis['id']}",
        ]
        for path in outsider_paths:
            assert client.get(path, headers=outsider).status_code == 404, path

        outsider_mutations = [
            client.patch(
                f"/v1/workspaces/{workspace_id}",
                headers=outsider,
                json={"name": "Unauthorized"},
            ),
            client.post(
                f"/v1/workspaces/{workspace_id}/members",
                headers=outsider,
                json={"email": "someone@example.test"},
            ),
            client.delete(
                f"/v1/workspaces/{workspace_id}/members/member-b",
                headers=outsider,
            ),
            client.post(
                f"/v1/workspaces/{workspace_id}/projects",
                headers=outsider,
                json={"name": "Unauthorized", "context": ""},
            ),
            client.patch(
                f"/v1/projects/{project_id}",
                headers=outsider,
                json={"name": "Unauthorized", "context": "", "revision": 1},
            ),
            client.delete(f"/v1/projects/{project_id}", headers=outsider),
            client.post(
                f"/v1/projects/{project_id}/requirements",
                headers=outsider,
                json={"title": "Unauthorized", "story": "Unauthorized."},
            ),
            client.put(
                f"/v1/requirements/{requirement_id}",
                headers=outsider,
                json={
                    "title": "Unauthorized",
                    "story": "Unauthorized.",
                    "base_version_id": second_version["id"],
                    "revision": 2,
                },
            ),
            client.post(
                analysis_path,
                headers={**outsider, "Idempotency-Key": "journey-outsider-analysis"},
                json={"version_id": second_version["id"]},
            ),
        ]
        assert [response.status_code for response in outsider_mutations] == [404] * len(
            outsider_mutations
        )
        assert provider.calls == 2
        assert (
            client.get(f"/v1/requirements/{requirement_id}", headers=owner).json()["revision"] == 2
        )

        removed = client.delete(
            f"/v1/workspaces/{workspace_id}/members/member-b",
            headers=owner,
        )
        assert removed.status_code == 204
        assert client.get(f"/v1/projects/{project_id}", headers=member).status_code == 404
        assert client.get(f"/v1/requirements/{requirement_id}", headers=member).status_code == 404
        assert (
            client.get(f"/v1/requirements/{requirement_id}/versions", headers=member).status_code
            == 404
        )
        assert client.get(analysis_path, headers=member).status_code == 404
        assert client.get(f"/v1/analyses/{first_analysis['id']}", headers=member).status_code == 404
    finally:
        client.__exit__(None, None, None)
        Base.metadata.drop_all(engine)
        engine.dispose()

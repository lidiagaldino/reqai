import json
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from reqai.api.dependencies import get_session
from reqai.application.ports.llm_provider import (
    LLMAccessDeniedError,
    LLMAuthenticationError,
    LLMInvalidRequestError,
    LLMInvalidResponseError,
    LLMModelUnavailableError,
    LLMOutputEvidenceInvalidError,
    LLMOutputIncompleteError,
    LLMOutputSchemaInvalidError,
    LLMRateLimitError,
    LLMRequestRejectedError,
    LLMTimeoutError,
    LLMUnavailableError,
)
from reqai.domain.analysis import AnalysisResult
from reqai.infrastructure.database import Base
from reqai.infrastructure.database.models import UsageDailyModel
from reqai.infrastructure.llm.structured_fake_provider import DeterministicAnalysisProvider
from reqai.infrastructure.settings import Settings
from reqai.main import create_app

TEST_SECRET = "analysis-tests-signing-secret-long-enough"
ISSUER = "https://reqai-analysis-test.supabase.co/auth/v1"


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
    app = create_app(
        Settings(
            _env_file=None,
            database_url=database_url,
            supabase_jwt_issuer=ISSUER,
            supabase_jwt_audience="authenticated",
            supabase_jwt_algorithms="HS256",
            supabase_jwt_secret=TEST_SECRET,
            max_calls_per_day=1,
        )
    )
    app.state.test_engine = engine

    def override_session():
        with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(engine)
    engine.dispose()


def headers(subject: str = "owner-1", email: str = "owner@example.com") -> dict[str, str]:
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


def create_requirement(client: TestClient) -> tuple[dict, dict[str, str]]:
    auth = headers()
    workspace = client.post("/v1/workspaces", headers=auth, json={"name": "Produto"})
    assert workspace.status_code == 201, workspace.text
    project = client.post(
        f"/v1/workspaces/{workspace.json()['id']}/projects",
        headers=auth,
        json={"name": "Pagamentos", "context": "Checkout de loja"},
    )
    assert project.status_code == 201, project.text
    requirement = client.post(
        f"/v1/projects/{project.json()['id']}/requirements",
        headers=auth,
        json={"title": "Pagar compra", "story": "Como cliente, quero pagar com cartão."},
    )
    assert requirement.status_code == 201, requirement.text
    return requirement.json(), auth


def test_analysis_persists_result_is_idempotent_and_enforces_tenant(client: TestClient) -> None:
    class CountingFakeProvider(DeterministicAnalysisProvider):
        def __init__(self) -> None:
            self.calls = 0
            self.messages = []

        async def generate(self, messages, schema, config):
            self.calls += 1
            self.messages = messages
            return await super().generate(messages, schema, config)

    provider = CountingFakeProvider()
    client.app.state.analysis_llm_provider = provider
    requirement, auth = create_requirement(client)
    path = f"/v1/requirements/{requirement['id']}/analyses"
    key = "analysis-integration-001"
    response = client.post(
        path,
        headers={**auth, "Idempotency-Key": key},
        json={"version_id": requirement["current_version"]["id"]},
    )

    assert response.status_code == 201, response.text
    analysis = response.json()
    assert analysis["status"] == "CONCLUIDA"
    assert analysis["is_fake"] is True
    assert analysis["provider"] == "fake"
    assert analysis["model_id"] == "deterministic-analysis-v1"
    assert analysis["version_id"] == requirement["current_version"]["id"]
    assert analysis["result"]["limitations"]
    prompt_input = json.loads(provider.messages[1].content)
    assert prompt_input == {
        "snapshot_id": requirement["current_version"]["id"],
        "title": "Pagar compra",
        "story": "Como cliente, quero pagar com cartão.",
        "context": "Checkout de loja",
        "confirmed_rules": [],
        "confirmed_answers": [],
        "locale": "pt-BR",
        "schema_version": "v1",
    }
    assert "owner@example.com" not in provider.messages[1].content
    assert "owner-1" not in provider.messages[1].content

    repeated = client.post(
        path,
        headers={**auth, "Idempotency-Key": key},
        json={"version_id": requirement["current_version"]["id"]},
    )
    assert repeated.status_code == 200
    assert repeated.json()["id"] == analysis["id"]
    assert provider.calls == 1

    assert client.get(f"/v1/analyses/{analysis['id']}", headers=auth).status_code == 200
    assert client.get(
        path,
        params={"version_id": requirement["current_version"]["id"]},
        headers=auth,
    ).json()["items"][0]["id"] == analysis["id"]
    assert client.get(
        f"/v1/analyses/{analysis['id']}", headers=headers("outsider", "out@example.com")
    ).status_code == 404

    updated = client.put(
        f"/v1/requirements/{requirement['id']}",
        headers=auth,
        json={
            "title": "Pagar compra atualizada",
            "story": "Como cliente, quero pagar com cartão.",
            "base_version_id": requirement["current_version"]["id"],
            "revision": 1,
        },
    )
    assert updated.status_code == 200, updated.text
    mismatch = client.post(
        path,
        headers={**auth, "Idempotency-Key": key},
        json={"version_id": updated.json()["current_version"]["id"]},
    )
    assert mismatch.status_code == 409
    assert client.get(path, headers=headers("outsider", "out@example.com")).status_code == 404

    second_fake = client.post(
        path,
        headers={**auth, "Idempotency-Key": "analysis-integration-002"},
        json={"version_id": updated.json()["current_version"]["id"]},
    )
    assert second_fake.status_code == 201
    assert provider.calls == 2

    history = client.get(path, headers=auth)
    assert history.status_code == 200
    assert [item["id"] for item in history.json()["items"]] == [
        second_fake.json()["id"],
        analysis["id"],
    ]
    assert [item["version_id"] for item in history.json()["items"]] == [
        updated.json()["current_version"]["id"],
        requirement["current_version"]["id"],
    ]

    first_page = client.get(path, params={"limit": 1}, headers=auth).json()
    assert first_page["items"][0]["id"] == second_fake.json()["id"]
    older_page = client.get(
        path,
        params={"limit": 1, "cursor": first_page["next_cursor"]},
        headers=auth,
    ).json()
    assert [item["id"] for item in older_page["items"]] == [analysis["id"]]
    assert older_page["next_cursor"] is None

    filtered_history = client.get(
        path,
        params={"version_id": requirement["current_version"]["id"]},
        headers=auth,
    ).json()
    assert [item["id"] for item in filtered_history["items"]] == [analysis["id"]]


def test_configured_provider_quota_does_not_call_provider_after_limit(client: TestClient) -> None:
    class ConfiguredProviderTestDouble(DeterministicAnalysisProvider):
        provider_name = "gemini"
        model_id = "gemini-test-model"
        model = "gemini-test-model"
        is_fake = False

        def __init__(self) -> None:
            self.calls = 0

        async def generate(self, messages, schema, config):
            self.calls += 1
            return await super().generate(messages, schema, config)

    provider = ConfiguredProviderTestDouble()
    client.app.state.analysis_llm_provider = provider
    requirement, auth = create_requirement(client)
    path = f"/v1/requirements/{requirement['id']}/analyses"
    first = client.post(
        path,
        headers={**auth, "Idempotency-Key": "analysis-configured-001"},
        json={"version_id": requirement["current_version"]["id"]},
    )
    assert first.status_code == 201
    with client.app.state.test_engine.connect() as usage:
        reservations = usage.execute(
            select(UsageDailyModel.scope_id, UsageDailyModel.reserved_calls)
        ).all()
    assert len(reservations) == 2
    assert sum(count for _, count in reservations) == 2
    assert sum(1 for scope_id, _ in reservations if scope_id == "global") == 1

    limited = client.post(
        path,
        headers={**auth, "Idempotency-Key": "analysis-configured-002"},
        json={"version_id": requirement["current_version"]["id"]},
    )
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"
    assert provider.calls == 1


class FailingProvider:
    provider_name = "gemini"
    model = "gemini-test-model"
    is_fake = False

    def __init__(self, error: Exception) -> None:
        self.error = error

    async def generate(self, messages, schema, config) -> AnalysisResult:
        raise self.error

    async def aclose(self) -> None:
        return None


@pytest.mark.parametrize(
    ("provider_error", "expected_code"),
    [
        (LLMRateLimitError(), "LLM_RATE_LIMITED"),
        (LLMOutputIncompleteError(), "LLM_OUTPUT_INCOMPLETE"),
        (LLMOutputSchemaInvalidError(), "LLM_OUTPUT_SCHEMA_INVALID"),
        (LLMOutputEvidenceInvalidError(), "LLM_OUTPUT_EVIDENCE_INVALID"),
        (LLMInvalidRequestError(), "LLM_INVALID_REQUEST"),
        (LLMAuthenticationError(), "LLM_AUTHENTICATION_FAILED"),
        (LLMAccessDeniedError(), "LLM_ACCESS_DENIED"),
        (LLMModelUnavailableError(), "LLM_MODEL_UNAVAILABLE"),
        (LLMTimeoutError(), "LLM_TIMEOUT"),
        (LLMUnavailableError(), "LLM_UNAVAILABLE"),
        (LLMInvalidResponseError(), "LLM_INVALID_RESPONSE"),
        (LLMRequestRejectedError(), "LLM_REQUEST_REJECTED"),
    ],
)
def test_provider_failures_are_sanitized_terminal_analysis_results(
    client: TestClient,
    provider_error: Exception,
    expected_code: str,
) -> None:
    client.app.state.analysis_llm_provider = FailingProvider(provider_error)
    requirement, auth = create_requirement(client)
    response = client.post(
        f"/v1/requirements/{requirement['id']}/analyses",
        headers={**auth, "Idempotency-Key": "analysis-rate-limit-001"},
        json={"version_id": requirement["current_version"]["id"]},
    )

    assert response.status_code == 201
    assert response.json()["status"] == "FALHA"
    assert response.json()["error"]["code"] == expected_code
    assert "api key" not in response.json()["error"]["message"].lower()
    assert response.json()["result"] is None


def test_unverifiable_provider_evidence_is_saved_as_sanitized_failure(
    client: TestClient,
) -> None:
    class InventedEvidenceProvider(DeterministicAnalysisProvider):
        async def generate(self, messages, schema, config):
            response = await super().generate(messages, schema, config)
            output = response.output.model_dump(mode="json")
            output["quality"][0]["evidence"] = [
                {"source": "story", "quote": "private invented quote"}
            ]
            return response.model_copy(update={"output": AnalysisResult.model_validate(output)})

    client.app.state.analysis_llm_provider = InventedEvidenceProvider()
    requirement, auth = create_requirement(client)
    response = client.post(
        f"/v1/requirements/{requirement['id']}/analyses",
        headers={**auth, "Idempotency-Key": "analysis-invalid-evidence-001"},
        json={"version_id": requirement["current_version"]["id"]},
    )

    assert response.status_code == 201
    assert response.json()["status"] == "FALHA"
    assert response.json()["error"]["code"] == "LLM_OUTPUT_EVIDENCE_INVALID"
    assert "private invented quote" not in response.text

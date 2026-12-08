import re

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from reqai.api.errors import install_error_handlers


def create_test_app() -> FastAPI:
    app = FastAPI()
    install_error_handlers(app)

    @app.get("/ok")
    def ok() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/missing")
    def missing() -> None:
        raise HTTPException(status_code=404, detail="Not found.")

    return app


def test_request_id_is_echoed_in_header_and_error_body() -> None:
    response = TestClient(create_test_app()).get("/missing", headers={"X-Request-ID": "trace-1.a"})

    assert response.status_code == 404
    assert response.headers["X-Request-ID"] == "trace-1.a"
    assert response.json()["error"]["request_id"] == "trace-1.a"


def test_invalid_request_id_is_replaced_with_a_bounded_server_id() -> None:
    response = TestClient(create_test_app()).get("/ok", headers={"X-Request-ID": "bad value"})

    request_id = response.headers["X-Request-ID"]
    assert re.fullmatch(r"[0-9a-f-]{36}", request_id)


def test_overlong_request_id_is_replaced() -> None:
    response = TestClient(create_test_app()).get("/ok", headers={"X-Request-ID": "x" * 65})

    assert len(response.headers["X-Request-ID"]) == 36

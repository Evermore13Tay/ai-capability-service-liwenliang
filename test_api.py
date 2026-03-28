from fastapi.testclient import TestClient

from capability_service import CapabilityService
from config import get_settings
from errors import CapabilityError
from main import app, get_capability_service


def override_settings() -> None:
    settings = get_settings()
    settings.capability_provider = "mock"
    settings.siliconflow_api_key = None


class FailingCapabilityService(CapabilityService):
    async def run(self, capability: str, payload: dict) -> str:
        raise CapabilityError(
            code="UPSTREAM_HTTP_ERROR",
            message="SiliconFlow returned an error response.",
            details={"status_code": 500},
            status_code=502,
        )


def test_run_text_summary_success() -> None:
    override_settings()
    client = TestClient(app)

    response = client.post(
        "/v1/capabilities/run",
        json={
            "capability": "text_summary",
            "input": {
                "text": "FastAPI makes it easy to build APIs quickly. "
                "This service wraps model capabilities behind one interface.",
                "max_length": 80,
            },
            "request_id": "test-request-1",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["data"]["result"]
    assert body["meta"]["request_id"] == "test-request-1"
    assert body["meta"]["capability"] == "text_summary"
    assert isinstance(body["meta"]["elapsed_ms"], int)


def test_run_text_summary_invalid_input() -> None:
    override_settings()
    client = TestClient(app)

    response = client.post(
        "/v1/capabilities/run",
        json={
            "capability": "text_summary",
            "input": {"max_length": 80},
        },
    )

    assert response.status_code == 422
    body = response.json()
    assert body["ok"] is False
    assert body["error"]["code"] == "INVALID_INPUT"
    assert body["meta"]["capability"] == "text_summary"


def test_run_unsupported_capability() -> None:
    override_settings()
    client = TestClient(app)

    response = client.post(
        "/v1/capabilities/run",
        json={
            "capability": "image_caption",
            "input": {"text": "hello"},
        },
    )

    assert response.status_code == 400
    body = response.json()
    assert body["ok"] is False
    assert body["error"]["code"] == "UNSUPPORTED_CAPABILITY"
    assert body["meta"]["capability"] == "image_caption"


def test_maps_upstream_error_to_standard_shape() -> None:
    app.dependency_overrides[get_capability_service] = lambda: FailingCapabilityService(get_settings())
    client = TestClient(app)

    response = client.post(
        "/v1/capabilities/run",
        json={
            "capability": "text_summary",
            "input": {"text": "hello world", "max_length": 80},
        },
    )

    assert response.status_code == 502
    body = response.json()
    assert body["ok"] is False
    assert body["error"]["code"] == "UPSTREAM_HTTP_ERROR"

    app.dependency_overrides.clear()

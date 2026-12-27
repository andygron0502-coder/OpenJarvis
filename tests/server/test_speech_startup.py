"""Speech discovery must not delay API server startup."""

import threading
from unittest.mock import MagicMock, patch

import pytest

fastapi = pytest.importorskip("fastapi")

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from openjarvis.core.config import JarvisConfig  # noqa: E402
from openjarvis.server.api_routes import speech_router  # noqa: E402
from openjarvis.server.speech_startup import start_speech_discovery  # noqa: E402

DISCOVER = "openjarvis.speech._discovery.get_speech_backend"


@pytest.fixture
def app():
    app = FastAPI()
    app.state.speech_backend = None
    app.include_router(speech_router)
    return app


def test_stalled_discovery_does_not_block_and_reports_loading(app):
    release = threading.Event()
    backend = MagicMock(backend_id="mock")
    backend.health.return_value = True

    def stalled(_config):
        assert release.wait(10)
        return backend

    client = TestClient(app)
    with patch(DISCOVER, side_effect=stalled):
        thread = start_speech_discovery(app, JarvisConfig())
        try:
            assert thread.daemon
            health = client.get("/v1/speech/health").json()
            assert health["available"] is False
            assert health["loading"] is True
            response = client.post(
                "/v1/speech/transcribe",
                files={"file": ("test.wav", b"audio", "audio/wav")},
            )
            assert response.status_code == 503
        finally:
            release.set()
            thread.join(10)

    assert app.state.speech_backend is backend
    health = client.get("/v1/speech/health").json()
    assert health["available"] is True
    assert not health.get("loading")


@pytest.mark.parametrize(
    "outcome", [{"return_value": None}, {"side_effect": RuntimeError("no model")}]
)
def test_failed_discovery_clears_loading(app, outcome):
    with patch(DISCOVER, **outcome):
        start_speech_discovery(app, JarvisConfig()).join(10)

    client = TestClient(app)
    health = client.get("/v1/speech/health").json()
    assert health == {"available": False, "reason": "No speech backend configured"}
    response = client.post(
        "/v1/speech/transcribe",
        files={"file": ("test.wav", b"audio", "audio/wav")},
    )
    assert response.status_code == 501

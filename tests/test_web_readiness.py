from fastapi.testclient import TestClient

from app.config import Settings
from app.web.server import create_web_app


def test_readiness_tracks_supervised_polling_state():
    settings = Settings(BOT_TOKEN="test-token", MONGODB_URI="mongodb://localhost")
    polling_status = {"active": False}
    app = create_web_app(settings, object(), object(), polling_status)

    with TestClient(app) as client:
        assert client.get("/ready").status_code == 503
        assert client.head("/ready").status_code == 503

        polling_status["active"] = True

        assert client.get("/ready").status_code == 200
        assert client.head("/ready").status_code == 200


def test_liveness_stays_healthy_during_telegram_polling_recovery():
    settings = Settings(BOT_TOKEN="test-token", MONGODB_URI="mongodb://localhost")
    polling_status = {"active": False}
    app = create_web_app(settings, object(), object(), polling_status)

    with TestClient(app) as client:
        assert client.get("/healthz").status_code == 200
        assert client.head("/healthz").status_code == 200
        assert client.get("/ready").status_code == 503


def test_webhook_mode_is_ready_without_polling_task():
    settings = Settings(
        BOT_TOKEN="test-token",
        MONGODB_URI="mongodb://localhost",
        POLLING=False,
        WEBHOOK_URL="https://example.onrender.com",
    )
    app = create_web_app(settings, object(), object(), {"active": False})

    with TestClient(app) as client:
        assert client.get("/ready").status_code == 200

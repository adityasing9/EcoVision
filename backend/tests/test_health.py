from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "EcoVision"
    assert "tagline" in data
    assert data["status"] == "operational"


def test_health_check_endpoint():
    # The context manager runs the lifespan, which loads the classifier. Health must
    # report 503 until that succeeds, so the model has to be initialised here.
    with TestClient(app) as started_client:
        response = started_client.get("/api/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "ml_system" in data
    assert data["ml_system"]["architecture"] == "efficientnet_b2"
    assert data["ml_system"]["model_loaded"] is True
    assert data["ml_system"]["classes_supported"] == 525
    assert "thresholds" in data


def test_health_reports_unavailable_when_model_cannot_load(monkeypatch):
    """A broken checkpoint must fail the health probe instead of silently returning 200."""
    from app.ml import classifier

    monkeypatch.setattr(classifier.classifier_service, "model", None)

    def _boom(*args, **kwargs):
        raise RuntimeError("graph unavailable")

    monkeypatch.setattr(classifier.classifier_service, "load_model", _boom)

    with TestClient(app) as started_client:
        response = started_client.get("/api/health")

    assert response.status_code == 503
    assert response.json()["status"] == "degraded"
    assert response.json()["ml_system"]["model_loaded"] is False

import io
import numpy as np
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from app.core.config import settings
from app.main import app

client = TestClient(app)


@pytest.fixture()
def onnx_provider(monkeypatch):
    """
    Pins the shared classifier service to the local ONNX provider.

    The default ``MODEL_PROVIDER`` is ``openai`` with an empty key, which the service
    must resolve to the ONNX fallback. Forcing that here keeps these tests offline and
    deterministic even when a developer has ``OPENAI_API_KEY`` exported in their shell.
    """
    from app.ml import classifier as classifier_module

    service = classifier_module.classifier_service
    monkeypatch.setattr(settings, "MODEL_PROVIDER", "onnx")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    monkeypatch.setattr(service, "openai", None)
    monkeypatch.setattr(service, "provider", "onnx")
    return service


def make_jpeg(size=(224, 224), color=(60, 120, 80)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, format="JPEG")
    return buffer.getvalue()


def test_predict_endpoint_with_valid_image(onnx_provider):
    # Create synthetic test image
    image_bytes = make_jpeg()

    response = client.post(
        "/api/predict",
        files={"file": ("bird.jpg", image_bytes, "image/jpeg")},
        params={"include_attention": True},
    )

    assert response.status_code == 200
    data = response.json()

    assert "top_prediction" in data
    assert "alternative_predictions" in data
    assert "confidence_level" in data
    assert data["confidence_level"] in [
        "Likely identified",
        "Possible identification",
        "Identification uncertain",
    ]
    assert "disclaimer" in data
    # A blank solid-color synthetic image should be rejected under strict OOD/uncertainty gating
    assert data["is_non_bird"] is True
    assert data["is_uncertain"] is True
    assert data["top_prediction"]["species_id"] == "non-bird"
    assert data["alternative_predictions"] == []
    assert data["attention_heatmap"] is None
    # A rejected identification carries no explanation either.
    assert data["explanation_method"] is None
    assert data["species_details"] is None
    assert data["model_architecture"] == "efficientnet_b2"


def test_predict_invalid_file_type():
    response = client.post(
        "/api/predict",
        files={"file": ("test.txt", b"plain text is not an image", "text/plain")},
    )
    assert response.status_code == 415  # Unsupported media type


def test_predict_onnx_top5_attention_and_explanation_contract(onnx_provider, monkeypatch):
    """
    Pins the accepted-identification contract: top-5 candidates, an occlusion overlay
    and the matching ``explanation_method``.

    The graph is stubbed deliberately: these assertions describe the API shape, not one
    checkpoint's opinion of a synthetic frame, so they stay stable and need no download.
    """
    from app.ml import classifier as classifier_module
    from app.ml.model_labels import MODEL_LABELS, NUM_MODEL_CLASSES

    peacock = MODEL_LABELS.index("PEACOCK")
    barn_owl = MODEL_LABELS.index("BARN OWL")
    sparrow = MODEL_LABELS.index("HOUSE SPARROW")
    batch_shapes = []

    class StubOnnxModel:
        input_size = 260

        def predict(self, batch):
            batch_shapes.append(batch.shape)
            logits = np.full((batch.shape[0], NUM_MODEL_CLASSES), -12.0, dtype=np.float32)
            logits[:, peacock] = 8.0
            logits[:, barn_owl] = 3.0
            logits[:, sparrow] = 1.5
            return logits

    monkeypatch.setattr(onnx_provider, "model", StubOnnxModel())
    monkeypatch.setattr(
        classifier_module,
        "render_attention_overlay_base64",
        lambda **kwargs: "data:image/png;base64,stub-overlay",
    )

    response = client.post(
        "/api/predict",
        files={"file": ("peafowl.jpg", make_jpeg(size=(300, 300)), "image/jpeg")},
        params={"include_attention": True},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["is_non_bird"] is False
    assert data["confidence_level"] == "Likely identified"
    assert data["top_prediction"]["species_id"] == "indian-peafowl"
    assert data["species_details"]["id"] == "indian-peafowl"

    # Top-5: one primary plus four alternatives, ordered by confidence.
    assert len(data["alternative_predictions"]) == 4
    assert 1 + len(data["alternative_predictions"]) == settings.TOP_K_PREDICTIONS
    confidences = [candidate["confidence"] for candidate in data["alternative_predictions"]]
    assert confidences == sorted(confidences, reverse=True)
    assert data["top_prediction"]["confidence"] > confidences[0]

    assert data["attention_heatmap"] == "data:image/png;base64,stub-overlay"
    assert data["explanation_method"] == "occlusion"

    # TTA feeds the frame and its mirror through in a single batch.
    assert batch_shapes and batch_shapes[0][0] == (2 if settings.ENABLE_TTA else 1)


def test_openai_provider_is_not_selected_without_an_api_key(monkeypatch, caplog):
    """
    ``MODEL_PROVIDER=openai`` with an empty key must degrade to ONNX rather than
    constructing an OpenAI client that cannot authenticate.
    """
    from app.ml import classifier as classifier_module
    from app.ml import model as model_module

    created = {}

    class StubOnnxClassifier:
        """Stands in for the graph so this test needs no model download or inference."""

        def __init__(self, model_id, model_path=None):
            created["model_id"] = model_id
            created["model_path"] = model_path
            self.input_size = 260

    monkeypatch.setattr(model_module, "BirdSpeciesClassifier", StubOnnxClassifier)
    monkeypatch.setattr(settings, "MODEL_PROVIDER", "openai")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")

    service = classifier_module.BirdClassifierService()
    service.load_model()

    assert service.provider == "onnx"
    assert service.openai is None
    assert isinstance(service.model, StubOnnxClassifier)
    assert created["model_id"] == settings.MODEL_ID
    assert service.architecture == settings.MODEL_ARCHITECTURE
    assert any("falling back" in record.message.lower() for record in caplog.records)

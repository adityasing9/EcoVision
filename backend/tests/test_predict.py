import io
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_predict_endpoint_with_valid_image():
    # Create synthetic test image
    img = Image.new("RGB", (224, 224), color=(60, 120, 80))
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG")
    image_bytes = buffer.getvalue()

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


def test_predict_invalid_file_type():
    response = client.post(
        "/api/predict",
        files={"file": ("test.txt", b"plain text is not an image", "text/plain")},
    )
    assert response.status_code == 415  # Unsupported media type

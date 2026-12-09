"""
Hermetic tests for the OpenAI vision provider and species-name resolution.

Nothing here touches the network or needs a credential:

* ``OpenAIBirdClassifier._post`` (the only HTTP call in the provider) is replaced
  by a canned Responses-API payload, and ``urllib.request.urlopen`` is additionally
  guarded so an accidental live call fails loudly instead of silently succeeding.
* The classifier service is constructed directly and handed a stubbed provider, so
  neither FastAPI's lifespan nor the ONNX graph is involved.
"""

import io
import json
import re
import urllib.request

import pytest
from PIL import Image

from app.core.config import settings
from app.ml.classifier import BirdClassifierService
from app.ml.model_labels import MODEL_LABELS
from app.ml.openai_classifier import (
    MAX_IMAGE_EDGE,
    OpenAIBirdClassifier,
    prepare_image,
)
from app.ml.species_map import MODEL_SPECIES_IDS, resolve_species_name
from app.schemas.prediction import ConfidenceLevel

# Obvious placeholder so the constructor's non-empty check passes. It is never
# used for a request because ``_post`` is stubbed in every test that builds a client.
PLACEHOLDER_CREDENTIAL = "not-a-real-key"

PRIMARY_IDENTIFICATION = {
    "is_bird": True,
    "species": "Indian Peafowl",
    "scientific_name": "Pavo cristatus",
    "confidence": 0.93,
    "alternatives": [
        {"species": "Indian Roller", "confidence": 0.31},
        {"species": "House Sparrow", "confidence": 0.12},
    ],
}


# --------------------------------------------------------------------------- helpers


def make_image(size=(320, 240), color=(90, 140, 110)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, format="JPEG")
    return buffer.getvalue()


def responses_payload(identification: dict) -> dict:
    """Canned Responses-API envelope (nested ``output[].content[]`` form)."""
    return {
        "id": "resp_offline",
        "object": "response",
        "output": [
            {
                "type": "message",
                "role": "assistant",
                "content": [{"type": "output_text", "text": json.dumps(identification)}],
            }
        ],
    }


def stub_http(monkeypatch, response: dict, captured: list = None) -> None:
    """
    Replaces the provider's HTTP layer for the duration of a test.

    ``_post`` is patched on the class, so instances created before or after the
    patch share the stub.
    """

    def fake_post(self, payload):
        if captured is not None:
            captured.append(payload)
        return response

    monkeypatch.setattr(OpenAIBirdClassifier, "_post", fake_post)


def build_client(
    monkeypatch,
    identification: dict = None,
    response: dict = None,
    captured: list = None,
) -> OpenAIBirdClassifier:
    if response is None:
        response = responses_payload(identification or PRIMARY_IDENTIFICATION)
    stub_http(monkeypatch, response, captured)
    return OpenAIBirdClassifier(api_key=PLACEHOLDER_CREDENTIAL, model=settings.OPENAI_MODEL)


def build_openai_service(
    monkeypatch,
    identification: dict = None,
    captured: list = None,
) -> BirdClassifierService:
    """A service pinned to the OpenAI provider, without app startup or ONNX."""
    service = BirdClassifierService()
    service.openai = build_client(monkeypatch, identification, captured=captured)
    service.provider = "openai"
    return service


@pytest.fixture(autouse=True)
def guard_network(monkeypatch):
    """Any attempt to leave the process is a test failure, not a slow request."""

    def _blocked(*args, **kwargs):
        raise AssertionError("network access attempted in an offline test")

    monkeypatch.setattr(urllib.request, "urlopen", _blocked)


# --------------------------------------------------------------------- ranked()


def test_ranked_sorts_by_confidence_descending_and_keeps_primary_first():
    raw = {
        "is_bird": True,
        "species": "Indian Peafowl",
        "scientific_name": "Pavo cristatus",
        "confidence": 0.91,
        "alternatives": [
            {"species": "Indian Roller", "confidence": 0.28},
            {"species": "House Sparrow", "confidence": 0.55},
            {"species": "", "confidence": 0.99},  # empty names are dropped
        ],
    }

    ranked = OpenAIBirdClassifier.ranked(raw)

    assert [entry["species"] for entry in ranked] == [
        "Indian Peafowl",
        "House Sparrow",
        "Indian Roller",
    ]
    confidences = [entry["confidence"] for entry in ranked]
    assert confidences == sorted(confidences, reverse=True)
    assert ranked[0] == {
        "species": "Indian Peafowl",
        "scientific_name": "Pavo cristatus",
        "confidence": pytest.approx(0.91),
    }


def test_ranked_ties_keep_the_primary_species_first():
    """The sort is stable, so an equal-confidence alternative never outranks the primary."""
    raw = {
        "is_bird": True,
        "species": "Indian Roller",
        "scientific_name": "Coracias benghalensis",
        "confidence": 0.50,
        "alternatives": [
            {"species": "House Sparrow", "confidence": 0.50},
            {"species": "Osprey", "confidence": 0.10},
        ],
    }

    ranked = OpenAIBirdClassifier.ranked(raw)

    assert [entry["species"] for entry in ranked] == [
        "Indian Roller",
        "House Sparrow",
        "Osprey",
    ]


def test_ranked_returns_empty_list_for_non_bird_and_coerces_missing_confidence():
    assert OpenAIBirdClassifier.ranked(
        {"is_bird": False, "species": "", "scientific_name": "", "confidence": 0, "alternatives": []}
    ) == []

    ranked = OpenAIBirdClassifier.ranked(
        {"species": "Osprey", "confidence": None, "alternatives": [{"species": "Osprey"}]}
    )
    assert [entry["confidence"] for entry in ranked] == [0.0, 0.0]


# ------------------------------------------------------------------- identify()


def test_identify_parses_payload_and_never_embeds_the_credential(monkeypatch):
    captured = []
    client = build_client(monkeypatch, captured=captured)

    raw = client.identify(make_image())

    assert raw["species"] == "Indian Peafowl"
    assert raw["is_bird"] is True
    assert len(captured) == 1

    payload = captured[0]
    assert payload["model"] == settings.OPENAI_MODEL
    assert payload["text"]["format"]["type"] == "json_schema"
    assert payload["text"]["format"]["strict"] is True
    assert payload["text"]["format"]["name"] == "bird_identification"
    image_part = payload["input"][0]["content"][1]
    assert image_part["type"] == "input_image"
    assert image_part["image_url"].startswith("data:image/jpeg;base64,")
    # The key belongs in the Authorization header only, never in the model input.
    assert PLACEHOLDER_CREDENTIAL not in json.dumps(payload)


def test_identify_accepts_top_level_output_text(monkeypatch):
    response = {
        "id": "resp_offline",
        "output_text": json.dumps(
            {
                "is_bird": True,
                "species": "Osprey",
                "scientific_name": "Pandion haliaetus",
                "confidence": 0.77,
                "alternatives": [],
            }
        ),
    }
    client = build_client(monkeypatch, response=response)

    assert client.identify(make_image())["species"] == "Osprey"


def test_identify_raises_when_response_carries_no_text(monkeypatch):
    client = build_client(monkeypatch, response={"output": []})

    with pytest.raises(RuntimeError, match="no output text"):
        client.identify(make_image())


def test_client_rejects_empty_credential():
    with pytest.raises(ValueError):
        OpenAIBirdClassifier(api_key="")


def test_prepare_image_downscales_and_reencodes_as_jpeg():
    prepared = prepare_image(make_image(size=(1600, 1200)))

    with Image.open(io.BytesIO(prepared)) as image:
        assert image.format == "JPEG"
        assert max(image.size) <= MAX_IMAGE_EDGE


# --------------------------------------------------- service: OpenAI provider path


def test_openai_service_maps_species_to_curated_monograph(monkeypatch):
    service = build_openai_service(monkeypatch, PRIMARY_IDENTIFICATION)

    result = service.predict_image(make_image())

    assert result.is_non_bird is False
    assert result.is_uncertain is False
    assert result.model_architecture == settings.OPENAI_MODEL
    assert result.confidence_level == ConfidenceLevel.HIGH

    top = result.top_prediction
    assert top.species_id == "indian-peafowl"
    assert top.common_name == "Indian Peafowl"
    assert top.scientific_name == "Pavo cristatus"
    assert top.confidence == pytest.approx(0.93)
    assert top.confidence_percentage == pytest.approx(93.0)

    assert result.species_details is not None
    assert result.species_details.id == "indian-peafowl"
    assert result.species_details.common_name == "Indian Peafowl"
    assert result.species_details.scientific_name == "Pavo cristatus"
    assert result.species_details.family == "Phasianidae"

    # Alternatives are ranked descending and mapped through the same resolver.
    assert [candidate.species_id for candidate in result.alternative_predictions] == [
        "indian-roller",
        "house-sparrow",
    ]
    assert [candidate.confidence for candidate in result.alternative_predictions] == [
        pytest.approx(0.31),
        pytest.approx(0.12),
    ]

    # The hosted provider has no occlusion heatmap.
    assert result.attention_heatmap is None
    assert result.explanation_method is None


def test_openai_service_ranks_scrambled_alternatives_descending(monkeypatch):
    identification = {
        "is_bird": True,
        "species": "Osprey",
        "scientific_name": "Pandion haliaetus",
        "confidence": 0.88,
        "alternatives": [
            {"species": "Osprey", "confidence": 0.20},
            {"species": "Brahminy Kite", "confidence": 0.64},
        ],
    }
    service = build_openai_service(monkeypatch, identification)

    result = service.predict_image(make_image())

    assert result.top_prediction.species_id == "osprey"
    assert [candidate.species_id for candidate in result.alternative_predictions] == [
        "brahminy-kite",
        "osprey",
    ]


def test_openai_service_non_bird_response_yields_rejected_result(monkeypatch):
    identification = {
        "is_bird": False,
        "species": "",
        "scientific_name": "",
        "confidence": 0.0,
        "alternatives": [],
    }
    service = build_openai_service(monkeypatch, identification)

    result = service.predict_image(make_image())

    assert result.is_non_bird is True
    assert result.is_uncertain is True
    assert result.confidence_level == ConfidenceLevel.LOW
    assert result.top_prediction.species_id == "non-bird"
    assert result.top_prediction.common_name == "No Bird Detected"
    assert result.top_prediction.confidence == 0.0
    assert result.alternative_predictions == []
    assert result.species_details is None
    assert result.attention_heatmap is None
    assert result.explanation_method is None
    assert result.guidance_message
    assert result.threshold_applied == settings.CONFIDENCE_NON_BIRD_THRESHOLD


def test_openai_service_treats_bird_without_species_as_non_bird(monkeypatch):
    """A blank species name is not a usable identification, even with is_bird=true."""
    identification = {
        "is_bird": True,
        "species": "",
        "scientific_name": "",
        "confidence": 0.5,
        "alternatives": [],
    }
    service = build_openai_service(monkeypatch, identification)

    result = service.predict_image(make_image())

    assert result.is_non_bird is True
    assert result.top_prediction.common_name == "No Bird Detected"
    assert result.species_details is None


def test_openai_service_unknown_bird_name_gets_stable_slug_and_does_not_raise(monkeypatch):
    identification = {
        "is_bird": True,
        "species": "Zzyzx Test-Warbler",
        "scientific_name": "Zzyzx testus",
        "confidence": 0.82,
        "alternatives": [{"species": "House Sparrow", "confidence": 0.30}],
    }
    service = build_openai_service(monkeypatch, identification)

    first = service.predict_image(make_image())
    second = service.predict_image(make_image())

    assert first.is_non_bird is False
    assert first.top_prediction.species_id == "zzyzx-test-warbler"
    assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", first.top_prediction.species_id)
    assert first.top_prediction.common_name == "Zzyzx Test-Warbler"
    # No curated monograph exists, so the response must not fabricate one.
    assert first.species_details is None
    assert first.top_prediction.species_id == second.top_prediction.species_id


# ------------------------------------------------------ resolve_species_name()


def test_resolve_species_name_prefers_curated_monograph():
    resolved = resolve_species_name("Indian Peafowl", "Pavo cristatus")

    assert resolved["species_id"] == "indian-peafowl"
    assert resolved["common_name"] == "Indian Peafowl"
    assert resolved["scientific_name"] == "Pavo cristatus"
    assert resolved["curated"] is not None
    assert resolved["curated"]["id"] == "indian-peafowl"
    assert resolved["curated"]["family"] == "Phasianidae"


def test_resolve_species_name_accepts_scientific_name_only():
    resolved = resolve_species_name("", "Pavo cristatus")

    assert resolved["species_id"] == "indian-peafowl"
    assert resolved["common_name"] == "Indian Peafowl"


def test_resolve_species_name_maps_model_label_without_monograph():
    resolved = resolve_species_name("Abbotts Babbler")

    assert MODEL_LABELS[0] == "ABBOTTS BABBLER"
    assert resolved["species_id"] == MODEL_SPECIES_IDS[0] == "abbotts-babbler"
    assert resolved["common_name"] == "Abbotts Babbler"
    assert resolved["scientific_name"] == ""
    assert resolved["curated"] is None


def test_resolve_species_name_maps_model_label_that_has_a_monograph():
    """'PEACOCK' is the model class for the curated Indian Peafowl monograph."""
    resolved = resolve_species_name("Peacock")

    assert resolved["species_id"] == "indian-peafowl"
    assert resolved["common_name"] == "Indian Peafowl"
    assert resolved["scientific_name"] == "Pavo cristatus"
    assert resolved["curated"] is not None


def test_resolve_species_name_unknown_name_falls_back_to_slug():
    resolved = resolve_species_name("Zzyzx Test-Warbler", "Zzyzx testus")

    assert resolved["species_id"] == "zzyzx-test-warbler"
    assert resolved["common_name"] == "Zzyzx Test-Warbler"
    assert resolved["scientific_name"] == "Zzyzx testus"
    assert resolved["curated"] is None
    # Stable and idempotent: the same input always produces the same id.
    assert resolve_species_name("Zzyzx Test-Warbler")["species_id"] == resolved["species_id"]


@pytest.mark.parametrize("empty", ["", "   "])
def test_resolve_species_name_empty_string_is_unidentified(empty):
    resolved = resolve_species_name(empty)

    assert resolved["species_id"] == "unidentified"
    assert resolved["common_name"] == "Unidentified bird"
    assert resolved["scientific_name"] == ""
    assert resolved["curated"] is None

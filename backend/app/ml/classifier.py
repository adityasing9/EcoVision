"""
EcoVision Bird Species Classifier Service.

Two interchangeable providers behind one result contract:

* ``openai`` — the OpenAI vision model (default when ``OPENAI_API_KEY`` is set).
* ``onnx``   — the local EfficientNet-B2 export, used for offline/self-hosted runs.

Both feed the same confidence gating, top-5 ranking and species-monograph lookup,
so the API response is identical in shape regardless of provider.
"""

import logging
from typing import List, Optional

import numpy as np

from app.core.config import settings
from app.ml.attention import render_attention_overlay_base64
from app.ml.model_labels import NUM_MODEL_CLASSES
from app.ml.openai_classifier import OpenAIBirdClassifier
from app.ml.preprocessing import build_batch, load_rgb_image, softmax
from app.ml.species_map import (
    get_common_name_by_index,
    get_curated_species_by_index,
    get_scientific_name_by_index,
    get_species_id_by_index,
    resolve_species_name,
)
from app.schemas.prediction import ConfidenceLevel, PredictionCandidate, PredictionResult
from app.schemas.species import SpeciesResponse

logger = logging.getLogger("ecovision.ml.classifier")


class BirdClassifierService:
    def __init__(self):
        self.model = None  # ONNX provider
        self.openai: Optional[OpenAIBirdClassifier] = None
        self.provider = "onnx"
        self.num_classes = NUM_MODEL_CLASSES
        self.top_k = max(1, min(settings.TOP_K_PREDICTIONS, NUM_MODEL_CLASSES))

    # ------------------------------------------------------------------ lifecycle
    def load_model(self) -> None:
        """Initialises the configured provider once, during the FastAPI lifespan."""
        if self.ready:
            return

        wants_openai = settings.MODEL_PROVIDER.lower() == "openai"
        if wants_openai and settings.OPENAI_API_KEY:
            self.openai = OpenAIBirdClassifier(
                api_key=settings.OPENAI_API_KEY,
                model=settings.OPENAI_MODEL,
            )
            self.provider = "openai"
            logger.info(f"Classifier ready: OpenAI vision model '{settings.OPENAI_MODEL}'.")
            return

        if wants_openai:
            logger.warning(
                "MODEL_PROVIDER=openai but OPENAI_API_KEY is empty; falling back to the local ONNX model."
            )

        # Imported lazily so the OpenAI deployment never pays for onnxruntime.
        from app.ml.model import BirdSpeciesClassifier

        self.model = BirdSpeciesClassifier(settings.MODEL_ID, settings.MODEL_ONNX_PATH or None)
        self.provider = "onnx"
        logger.info(f"Classifier ready: ONNX EfficientNet-B2, {self.num_classes} species.")

    @property
    def ready(self) -> bool:
        return self.openai is not None or self.model is not None

    @property
    def architecture(self) -> str:
        return settings.OPENAI_MODEL if self.provider == "openai" else settings.MODEL_ARCHITECTURE

    # ------------------------------------------------------------------ inference
    def predict_image(
        self,
        image_bytes: bytes,
        include_attention: bool = True,
    ) -> PredictionResult:
        if not self.ready:
            self.load_model()

        if self.openai is not None:
            return self._predict_with_openai(image_bytes)
        return self._predict_with_onnx(image_bytes, include_attention)

    def _predict_with_openai(self, image_bytes: bytes) -> PredictionResult:
        raw = self.openai.identify(image_bytes)

        if not raw.get("is_bird") or not raw.get("species"):
            empty = PredictionCandidate(
                species_id="non-bird",
                common_name="No Bird Detected",
                scientific_name="Non-avian subject / out-of-distribution",
                confidence=0.0,
                confidence_percentage=0.0,
            )
            return self._assemble(
                candidates=[empty],
                alternatives=[],
                is_non_bird=True,
                species_details=None,
                guidance=(
                    "No bird detected in this photograph. The image appears to contain everyday "
                    "objects, scenery or a subject outside the supported species. Please photograph "
                    "a wild bird clearly in frame."
                ),
                attention=None,
                explanation=None,
            )

        candidates: List[PredictionCandidate] = []
        curated = None
        for rank, entry in enumerate(OpenAIBirdClassifier.ranked(raw)[: self.top_k]):
            resolved = resolve_species_name(
                entry.get("species", ""), entry.get("scientific_name", "")
            )
            confidence = max(0.0, min(1.0, float(entry.get("confidence") or 0.0)))
            candidates.append(
                PredictionCandidate(
                    species_id=resolved["species_id"],
                    common_name=resolved["common_name"],
                    scientific_name=resolved["scientific_name"],
                    confidence=round(confidence, 4),
                    confidence_percentage=round(confidence * 100.0, 1),
                )
            )
            if rank == 0:
                curated = resolved["curated"]

        return self._assemble(
            candidates=candidates,
            alternatives=candidates[1:],
            is_non_bird=False,
            species_details=SpeciesResponse(**curated) if curated else None,
            guidance=None,
            attention=None,
            explanation=None,
        )

    def _predict_with_onnx(self, image_bytes: bytes, include_attention: bool) -> PredictionResult:
        from PIL import ImageOps

        image = load_rgb_image(image_bytes)
        input_size = self.model.input_size

        images = [image]
        if settings.ENABLE_TTA:
            images.append(ImageOps.mirror(image))

        batch = build_batch(images, input_size)
        probabilities = softmax(self.model.predict(batch)).mean(axis=0)
        top_indices = np.argsort(-probabilities)[: self.top_k]

        candidates: List[PredictionCandidate] = []
        for index in top_indices:
            index = int(index)
            probability = float(probabilities[index])
            candidates.append(
                PredictionCandidate(
                    species_id=get_species_id_by_index(index),
                    common_name=get_common_name_by_index(index),
                    scientific_name=get_scientific_name_by_index(index),
                    confidence=round(probability, 4),
                    confidence_percentage=round(probability * 100.0, 1),
                )
            )

        top_class_index = int(top_indices[0])
        curated = get_curated_species_by_index(top_class_index)
        attention = None
        if include_attention:
            attention = render_attention_overlay_base64(
                predict_batch=self.model.predict,
                base_tensor=batch[0],
                original=image,
                target_index=top_class_index,
            )

        return self._assemble(
            candidates=candidates,
            alternatives=candidates[1:],
            is_non_bird=False,
            species_details=SpeciesResponse(**curated) if curated else None,
            guidance=None,
            attention=attention,
            explanation="occlusion" if attention else None,
        )

    # ------------------------------------------------------------------ result shaping
    def _assemble(
        self,
        candidates: List[PredictionCandidate],
        alternatives: List[PredictionCandidate],
        is_non_bird: bool,
        species_details: Optional[SpeciesResponse],
        guidance: Optional[str],
        attention: Optional[str],
        explanation: Optional[str],
    ) -> PredictionResult:
        """
        Applies the shared confidence gate. A provider that already declared
        "not a bird" skips straight to the rejected result.
        """
        top_pred = candidates[0]
        margin = top_pred.confidence - (alternatives[0].confidence if alternatives else 0.0)

        high_th = settings.CONFIDENCE_HIGH_THRESHOLD
        med_th = settings.CONFIDENCE_MEDIUM_THRESHOLD
        strict_th = settings.CONFIDENCE_STRICT_THRESHOLD
        margin_th = settings.CONFIDENCE_MARGIN_THRESHOLD
        non_bird_th = settings.CONFIDENCE_NON_BIRD_THRESHOLD

        if is_non_bird:
            return PredictionResult(
                top_prediction=top_pred,
                alternative_predictions=[],
                confidence_level=ConfidenceLevel.LOW,
                threshold_applied=non_bird_th,
                is_uncertain=True,
                is_non_bird=True,
                guidance_message=guidance or "",
                species_details=None,
                attention_heatmap=None,
                explanation_method=None,
                model_architecture=self.architecture,
            )

        rejected_by_strict = settings.STRICT_IDENTIFICATION and (
            top_pred.confidence < strict_th or margin < margin_th
        )

        if not rejected_by_strict and top_pred.confidence >= high_th:
            confidence_level = ConfidenceLevel.HIGH
            is_uncertain = False
            message = guidance or (
                f"Strong visual match for {top_pred.common_name} "
                f"({top_pred.confidence_percentage}%). Cross-check range, habitat and season "
                f"before treating the record as verified."
            )
        elif not rejected_by_strict and top_pred.confidence >= med_th:
            confidence_level = ConfidenceLevel.MEDIUM
            is_uncertain = False
            message = guidance or (
                f"Moderate confidence for {top_pred.common_name} "
                f"({top_pred.confidence_percentage}%). Review the alternatives below or capture "
                f"a clearer view of bill, head and plumage."
            )
        elif top_pred.confidence < non_bird_th:
            return PredictionResult(
                top_prediction=PredictionCandidate(
                    species_id="non-bird",
                    common_name="No Bird Detected",
                    scientific_name="Non-avian subject / out-of-distribution",
                    confidence=top_pred.confidence,
                    confidence_percentage=top_pred.confidence_percentage,
                ),
                alternative_predictions=[],
                confidence_level=ConfidenceLevel.LOW,
                threshold_applied=non_bird_th,
                is_uncertain=True,
                is_non_bird=True,
                guidance_message=(
                    "No bird detected with sufficient confidence. The image appears to contain "
                    "everyday objects, scenery or a subject outside the supported species."
                ),
                species_details=None,
                attention_heatmap=None,
                explanation_method=None,
                model_architecture=self.architecture,
            )
        elif rejected_by_strict:
            return PredictionResult(
                top_prediction=PredictionCandidate(
                    species_id="non-bird",
                    common_name="No Exact Species Match",
                    scientific_name="Unidentified / ambiguous",
                    confidence=top_pred.confidence,
                    confidence_percentage=top_pred.confidence_percentage,
                ),
                alternative_predictions=[],
                confidence_level=ConfidenceLevel.LOW,
                threshold_applied=strict_th,
                is_uncertain=True,
                is_non_bird=True,
                guidance_message=(
                    f"No exact species match (best candidate {top_pred.common_name} at "
                    f"{top_pred.confidence_percentage}% with a {round(margin * 100, 1)}% margin). "
                    "EcoVision rejects ambiguous matches instead of guessing. Capture a clearer "
                    "close-up of the head, bill and plumage."
                ),
                species_details=None,
                attention_heatmap=None,
                explanation_method=None,
                model_architecture=self.architecture,
            )
        else:
            confidence_level = ConfidenceLevel.LOW
            is_uncertain = True
            message = guidance or (
                f"Low confidence ({top_pred.confidence_percentage}%). Identification is uncertain "
                f"due to distance, obstruction, lighting or plumage variation. Consult a local "
                f"field guide or an experienced observer."
            )

        return PredictionResult(
            top_prediction=top_pred,
            alternative_predictions=alternatives,
            confidence_level=confidence_level,
            threshold_applied=high_th if confidence_level == ConfidenceLevel.HIGH else med_th,
            is_uncertain=is_uncertain,
            is_non_bird=False,
            guidance_message=message,
            species_details=species_details,
            attention_heatmap=attention,
            explanation_method=explanation,
            model_architecture=self.architecture,
        )


classifier_service = BirdClassifierService()

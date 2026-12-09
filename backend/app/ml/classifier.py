"""
EcoVision Bird Species Classifier Service.

Runs the ONNX export of the fine-tuned EfficientNet-B2 checkpoint
``chriamue/bird-species-classifier`` (525 species): nearest-neighbour
preprocessing, optional flip test-time augmentation, top-5 ranking, uncertainty
gating and an occlusion-sensitivity attention map.
"""

import logging
from typing import List, Optional

import numpy as np
from PIL import ImageOps

from app.core.config import settings
from app.ml.attention import render_attention_overlay_base64
from app.ml.model import BirdSpeciesClassifier
from app.ml.model_labels import NUM_MODEL_CLASSES
from app.ml.preprocessing import build_batch, load_rgb_image, softmax
from app.ml.species_map import (
    get_common_name_by_index,
    get_curated_species_by_index,
    get_scientific_name_by_index,
    get_species_id_by_index,
)
from app.schemas.prediction import ConfidenceLevel, PredictionCandidate, PredictionResult
from app.schemas.species import SpeciesResponse

logger = logging.getLogger("ecovision.ml.classifier")


class BirdClassifierService:
    def __init__(self):
        self.model: Optional[BirdSpeciesClassifier] = None
        self.num_classes = NUM_MODEL_CLASSES
        self.top_k = max(1, min(settings.TOP_K_PREDICTIONS, NUM_MODEL_CLASSES))

    def load_model(self) -> None:
        """Opens the ONNX graph once, at backend startup."""
        if self.model is not None:
            return
        self.model = BirdSpeciesClassifier(settings.MODEL_ID, settings.MODEL_ONNX_PATH or None)

    def predict_image(
        self,
        image_bytes: bytes,
        include_attention: bool = True,
    ) -> PredictionResult:
        """
        Classifies an image, returning the top-5 candidates, a calibrated
        confidence level, optional ecological monograph and optional attention overlay.
        """
        if self.model is None:
            self.load_model()

        image = load_rgb_image(image_bytes)
        input_size = self.model.input_size

        # Test-time augmentation: average softmax over the original and its mirror.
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

        top_pred = candidates[0]
        alt_preds = candidates[1:]
        margin = top_pred.confidence - (alt_preds[0].confidence if alt_preds else 0.0)

        high_th = settings.CONFIDENCE_HIGH_THRESHOLD
        med_th = settings.CONFIDENCE_MEDIUM_THRESHOLD
        strict_th = settings.CONFIDENCE_STRICT_THRESHOLD
        margin_th = settings.CONFIDENCE_MARGIN_THRESHOLD
        non_bird_th = settings.CONFIDENCE_NON_BIRD_THRESHOLD

        rejected_by_strict = settings.STRICT_IDENTIFICATION and (
            top_pred.confidence < strict_th or margin < margin_th
        )
        is_non_bird = False

        if not rejected_by_strict and top_pred.confidence >= high_th:
            confidence_level = ConfidenceLevel.HIGH
            is_uncertain = False
            guidance = (
                f"Strong visual match for {top_pred.common_name} "
                f"({top_pred.confidence_percentage}%). Cross-check range, habitat and season "
                f"before treating the record as verified."
            )
        elif not rejected_by_strict and top_pred.confidence >= med_th:
            confidence_level = ConfidenceLevel.MEDIUM
            is_uncertain = False
            guidance = (
                f"Moderate confidence for {top_pred.common_name} "
                f"({top_pred.confidence_percentage}%). Review the alternatives below or capture "
                f"a clearer view of bill, head and plumage."
            )
        else:
            confidence_level = ConfidenceLevel.LOW
            is_uncertain = True

            if top_pred.confidence < non_bird_th:
                is_non_bird = True
                guidance = (
                    "No bird detected with sufficient confidence. The image appears to contain "
                    "everyday objects, scenery or a subject outside the 525 supported species. "
                    "Please photograph a wild bird clearly in frame."
                )
                common_label = "No Bird Detected"
                sci_label = "Non-avian subject / out-of-distribution"
            elif rejected_by_strict:
                is_non_bird = True
                guidance = (
                    f"No exact species match (best candidate {top_pred.common_name} at "
                    f"{top_pred.confidence_percentage}% with a {round(margin * 100, 1)}% margin). "
                    "EcoVision rejects ambiguous matches instead of guessing. Capture a clearer "
                    "close-up of the head, bill and plumage."
                )
                common_label = "No Exact Species Match"
                sci_label = "Unidentified / ambiguous"
            else:
                guidance = (
                    f"Low confidence ({top_pred.confidence_percentage}%). Identification is "
                    f"uncertain due to distance, obstruction, lighting or plumage variation. "
                    f"Consult a local field guide or an experienced observer."
                )

            if is_non_bird:
                top_pred = PredictionCandidate(
                    species_id="non-bird",
                    common_name=common_label,
                    scientific_name=sci_label,
                    confidence=top_pred.confidence,
                    confidence_percentage=top_pred.confidence_percentage,
                )

        top_class_index = int(top_indices[0])
        species_info = None if is_non_bird else get_curated_species_by_index(top_class_index)
        species_resp = SpeciesResponse(**species_info) if species_info else None

        attention_heatmap = None
        if include_attention and not is_non_bird:
            attention_heatmap = render_attention_overlay_base64(
                predict_batch=self.model.predict,
                base_tensor=batch[0],
                original=image,
                target_index=top_class_index,
            )

        return PredictionResult(
            top_prediction=top_pred,
            alternative_predictions=[] if is_non_bird else alt_preds,
            confidence_level=confidence_level,
            threshold_applied=high_th if confidence_level == ConfidenceLevel.HIGH else med_th,
            is_uncertain=is_uncertain,
            is_non_bird=is_non_bird,
            guidance_message=guidance,
            species_details=species_resp,
            attention_heatmap=attention_heatmap,
            explanation_method="occlusion" if attention_heatmap else None,
            model_architecture=settings.MODEL_ARCHITECTURE,
        )


classifier_service = BirdClassifierService()

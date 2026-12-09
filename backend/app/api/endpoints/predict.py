"""
Bird Species Identification Inference Endpoint.
"""

import logging
from fastapi import APIRouter, File, UploadFile, Query, HTTPException, status
from app.ml.classifier import classifier_service
from app.ml.preprocessing import ImageTooLargeError
from app.schemas.prediction import PredictionResult
from app.services.storage_service import storage_service

router = APIRouter(tags=["AI Identification"])
logger = logging.getLogger("ecovision.api.predict")


@router.post("/predict", response_model=PredictionResult)
def predict_bird_species(
    file: UploadFile = File(..., description="Bird photograph (JPEG, PNG, WebP)"),
    include_attention: bool = Query(
        True, description="Generate an occlusion-sensitivity attention heatmap"
    ),
):
    """
    Analyzes an uploaded bird photograph with the fine-tuned EfficientNet-B2 checkpoint
    (525 species). Computes top-5 predictions, confidence gating, ecological details for
    curated species, and an optional occlusion-sensitivity attention overlay.
    """
    content_type = file.content_type or "image/jpeg"
    contents = file.file.read()

    # Validate image file
    storage_service.validate_image_file(contents, content_type)

    try:
        result = classifier_service.predict_image(
            image_bytes=contents,
            include_attention=include_attention,
        )
        return result
    except ImageTooLargeError as too_large:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=str(too_large),
        )
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ve),
        )
    except Exception as e:
        logger.error(f"Inference pipeline failure: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Bird identification analysis encountered an unexpected server error.",
        )

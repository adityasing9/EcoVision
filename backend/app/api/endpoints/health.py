"""
Health and System Diagnostics Endpoint.
"""

from fastapi import APIRouter, Response, status
from app.core.config import settings
from app.db.supabase import get_supabase_client
from app.ml.classifier import classifier_service

router = APIRouter()


@router.get("/health", tags=["System"])
def health_check(response: Response):
    # Check database connectivity
    db_connected = False
    try:
        sb = get_supabase_client()
        res = sb.table("species").select("id", count="exact").limit(1).execute()
        db_connected = True
    except Exception:
        db_connected = False

    model_loaded = classifier_service.ready
    if not model_loaded:
        # A load balancer must not keep an instance that cannot run inference in rotation.
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {
        "status": "healthy" if model_loaded else "degraded",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "database": {
            "connected": db_connected,
            "provider": "Supabase PostgreSQL",
        },
        "ml_system": {
            "architecture": settings.MODEL_ARCHITECTURE,
            "model_id": settings.OPENAI_MODEL
            if classifier_service.provider == "openai"
            else settings.MODEL_ID,
            "runtime": classifier_service.provider,
            "device": "cpu",
            "model_loaded": model_loaded,
            "classes_supported": classifier_service.num_classes,
        },
        "thresholds": {
            "high": settings.CONFIDENCE_HIGH_THRESHOLD,
            "medium": settings.CONFIDENCE_MEDIUM_THRESHOLD,
        },
    }

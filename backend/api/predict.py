"""
Vercel serverless entry point for the EcoVision identification API.

Vercel serves this module at /api/predict, so the routes here are declared with a
catch-all pattern: the path Vercel hands over is not the client's original URI.
Only the endpoints the deployed web app needs are exposed here; the full FastAPI
application in app.main remains the self-hosted/Render surface.

This endpoint spends the account's OpenAI credits and is public, so it validates
the upload, caps the decoded pixels, refuses cross-origin callers it does not
know, and applies a best-effort per-instance rate limit.
"""

import logging
import sys
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, File, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import settings  # noqa: E402
from app.ml.classifier import classifier_service  # noqa: E402
from app.ml.preprocessing import ImageTooLargeError  # noqa: E402

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ecovision.serverless")

# Origins allowed to call this API from a browser. CORS is not a security
# boundary, but it stops drive-by use from arbitrary pages.
ALLOWED_ORIGINS = [
    "https://ecovision-525.vercel.app",
    "https://ecovision-525-qwdxqws-projects.vercel.app",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

MAX_UPLOAD_BYTES = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

# Best-effort throttle. Serverless instances are ephemeral, so this bounds a
# single hot instance rather than the fleet; a durable limiter belongs in front.
RATE_LIMIT_WINDOW_SECONDS = 60
RATE_LIMIT_MAX_REQUESTS = 8
_recent_requests: dict[str, deque] = defaultdict(deque)


def _client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    return forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")


def _rate_limited(key: str) -> bool:
    now = time.monotonic()
    window = _recent_requests[key]
    while window and now - window[0] > RATE_LIMIT_WINDOW_SECONDS:
        window.popleft()
    if len(window) >= RATE_LIMIT_MAX_REQUESTS:
        return True
    window.append(now)
    return False


app = FastAPI(title="EcoVision API (serverless)", docs_url=None, redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/{path:path}")
def health(path: str = ""):
    ready = classifier_service.ready or classifier_service.load_model() is None
    return {
        "status": "healthy" if ready else "degraded",
        "service": "EcoVision API",
        "ml_system": {
            "provider": classifier_service.provider,
            "model_id": classifier_service.architecture,
            "model_loaded": classifier_service.ready,
        },
    }


@app.post("/{path:path}")
def predict(
    request: Request,
    path: str = "",
    file: UploadFile = File(...),
    include_attention: bool = Query(True),
):
    client = _client_key(request)
    if _rate_limited(client):
        logger.warning("rate limited %s", client)
        return JSONResponse(
            status_code=429,
            content={"detail": "Too many identification requests. Please retry shortly."},
            headers={"Retry-After": str(RATE_LIMIT_WINDOW_SECONDS)},
        )

    contents = file.file.read()
    if not contents:
        return JSONResponse(status_code=400, content={"detail": "Empty upload."})
    if len(contents) > MAX_UPLOAD_BYTES:
        return JSONResponse(
            status_code=413,
            content={"detail": f"Image exceeds the {settings.MAX_UPLOAD_SIZE_MB}MB limit."},
        )

    started = time.monotonic()
    try:
        result = classifier_service.predict_image(contents, include_attention=include_attention)
        elapsed = time.monotonic() - started
        logger.info(
            "predict ok provider=%s bytes=%d in %.2fs -> %s",
            classifier_service.provider,
            len(contents),
            elapsed,
            result.top_prediction.common_name,
        )
        return result.model_dump(mode="json")
    except ImageTooLargeError as too_large:
        return JSONResponse(status_code=413, content={"detail": str(too_large)})
    except ValueError as invalid:
        return JSONResponse(status_code=400, content={"detail": str(invalid)})
    except Exception as error:  # noqa: BLE001
        # Never relay the upstream body: it can contain provider account state or
        # a masked key fragment. The detail stays in the server log.
        logger.exception("identification failed: %s", error)
        return JSONResponse(status_code=502, content={"detail": "Identification failed. Please retry."})

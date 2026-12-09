# EcoVision FastAPI inference API — production image for Render.com
# CPU-only ONNX Runtime + EfficientNet-B2 (chriamue/bird-species-classifier, 525 species).
# No torch, no transformers: the runtime footprint fits Render's 512 MB tier.
FROM python:3.12-slim

# --- Runtime environment -----------------------------------------------------
# HF_HOME keeps the baked ONNX graph outside /app so the code tree stays clean.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HF_HOME=/models \
    HF_HUB_DISABLE_TELEMETRY=1

WORKDIR /app

# Dependencies before app code so this layer stays cached across code changes.
# onnxruntime/numpy/pillow ship manylinux wheels, so no compiler toolchain and no
# extra apt packages are needed on python:3.12-slim.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Bake the ~34 MB ONNX graph into the image: cold starts avoid the download, and
# the build fails loudly if the Hub or the artifact ever becomes unreachable.
# The graph lives in the `onnx/` subfolder and expects NCHW 260x260 input with a
# [batch, 525] logits output. HF_HOME=/models is set above, so hf_hub_download
# caches it at /models/hub/... inside this image layer.
RUN python -c "from huggingface_hub import hf_hub_download; hf_hub_download(repo_id='chriamue/bird-species-classifier', filename='onnx/model.onnx')"

# Non-root runtime user. /models is written only during the build above; it is
# then handed to the runtime user so the Hub cache stays readable without root.
RUN groupadd --gid 1000 appuser \
    && useradd --uid 1000 --gid 1000 --create-home --shell /usr/sbin/nologin appuser \
    && chown -R appuser:appuser /models

# Application code only (tests, caches and local env files are .dockerignored).
COPY --chown=appuser:appuser app ./app

USER appuser

# Render injects PORT; fall back to 8000 for local `docker run`.
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]

"""
EcoVision explainability: occlusion-sensitivity attention maps.

Grad-CAM needs backpropagation, which an ONNX Runtime session does not provide,
so this build measures visual importance without gradients: it masks each cell of
a grid, re-runs the graph, and records how far the predicted class probability
falls. Cells whose removal hurts the prediction most are the cells the model was
relying on. It answers the same question as Grad-CAM with the same exported graph.
"""

import base64
import io
import logging
from typing import Callable, Optional

import numpy as np
from PIL import Image

from app.ml.preprocessing import softmax

logger = logging.getLogger("ecovision.ml.attention")

OCCLUSION_GRID = 6
OCCLUSION_PATCH_FRACTION = 0.32
OCCLUSION_CHUNK_SIZE = 6
MAX_OVERLAY_PX = 640

PredictBatch = Callable[[np.ndarray], np.ndarray]


def _colorize(original: Image.Image, heatmap: np.ndarray, alpha: float = 0.45) -> Image.Image:
    """Blends a [0, 1] heatmap onto the photograph with a thermal palette."""
    width, height = original.size
    heat_image = Image.fromarray((np.clip(heatmap, 0, 1) * 255).astype(np.uint8))
    heat_image = heat_image.resize((width, height), Image.Resampling.BILINEAR)
    heat = np.asarray(heat_image, dtype=np.float32) / 255.0

    base = np.asarray(original.convert("RGB"), dtype=np.float32) / 255.0
    red = np.clip(1.5 - np.abs(4.0 * heat - 3.0), 0.0, 1.0)
    green = np.clip(1.5 - np.abs(4.0 * heat - 2.0), 0.0, 1.0)
    blue = np.clip(1.5 - np.abs(4.0 * heat - 1.0), 0.0, 1.0)
    colored = np.stack([red, green, blue], axis=-1)

    blended = np.clip((alpha * colored + (1.0 - alpha) * base) * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(blended)


def occlusion_attention_map(
    predict_batch: PredictBatch,
    base_tensor: np.ndarray,
    target_index: int,
    grid: int = OCCLUSION_GRID,
    patch_fraction: float = OCCLUSION_PATCH_FRACTION,
    chunk_size: int = OCCLUSION_CHUNK_SIZE,
) -> np.ndarray:
    """
    Returns a [0, 1] grid-sized importance map for ``target_index``.

    The occluded value is 0.0 in normalized space, i.e. the dataset mean colour.
    Passes run in small chunks because a full grid at once inflates the runtime's
    activation arena past a 512MB instance.
    """
    size = base_tensor.shape[1]
    base_logits = predict_batch(base_tensor[np.newaxis, ...])
    base_probability = float(softmax(base_logits)[0][target_index])

    cell = size / grid
    patch = max(1, int(cell * patch_fraction))
    occluded: list[np.ndarray] = []

    for row in range(grid):
        for column in range(grid):
            sample = base_tensor.copy()
            top = int(row * cell)
            left = int(column * cell)
            bottom = min(size, top + patch)
            right = min(size, left + patch)
            sample[:, top:bottom, left:right] = 0.0
            occluded.append(sample)

    drops: list[np.ndarray] = []
    for start in range(0, len(occluded), chunk_size):
        chunk = occluded[start : start + chunk_size]
        probs = softmax(predict_batch(np.stack(chunk)))[:, target_index]
        drops.append(np.clip(base_probability - probs, 0.0, None))

    values = np.concatenate(drops).reshape(grid, grid)
    spread = float(values.max() - values.min())
    if spread <= 1e-8:
        return np.zeros((grid, grid), dtype=np.float32)
    return ((values - values.min()) / spread).astype(np.float32)


def render_attention_overlay_base64(
    predict_batch: PredictBatch,
    base_tensor: np.ndarray,
    original: Image.Image,
    target_index: int,
) -> Optional[str]:
    """Builds a base64 PNG attention overlay, or None if it cannot be produced."""
    try:
        heatmap = occlusion_attention_map(predict_batch, base_tensor, target_index)
        overlay = _colorize(original, heatmap)
        overlay.thumbnail((MAX_OVERLAY_PX, MAX_OVERLAY_PX), Image.Resampling.LANCZOS)

        buffer = io.BytesIO()
        overlay.save(buffer, format="PNG", optimize=True)
        encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
        return f"data:image/png;base64,{encoded}"
    except Exception as e:
        logger.warning(f"Attention map generation skipped due to error: {e}")
        return None

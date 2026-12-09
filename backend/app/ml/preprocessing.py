"""
Image preprocessing and numeric helpers shared by inference and explainability.

The contract mirrors the checkpoint's ``preprocessor_config.json``: nearest
neighbour resize to the graph's input size, scale to [0, 1], then normalize with
the ImageNet mean/std used during training. The browser uses the identical
contract (``frontend/src/services/inferenceMath.ts``).
"""

import io
from typing import Sequence

import numpy as np
from PIL import Image, ImageOps

IMAGE_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGE_STD = np.array([0.47853944, 0.4732864, 0.47434163], dtype=np.float32)

# A decoded image costs ~4 bytes per pixel. Without this cap a 0.45MB upload of
# 12000x12000 pixels decodes to 1.4GB and takes the service down (it is public
# and unauthenticated), so the budget is checked before the pixels are decoded.
MAX_DECODE_PIXELS = 30_000_000


class ImageTooLargeError(ValueError):
    """Raised when an upload decodes beyond MAX_DECODE_PIXELS."""


def load_rgb_image(image_bytes: bytes) -> Image.Image:
    """Decodes an upload into an RGB image, rejecting oversized or unreadable files."""
    try:
        image = Image.open(io.BytesIO(image_bytes))
        width, height = image.size
        if width * height > MAX_DECODE_PIXELS:
            raise ImageTooLargeError(
                f"Image is {width}x{height} ({width * height / 1e6:.0f} MP); the limit is "
                f"{MAX_DECODE_PIXELS / 1e6:.0f} MP. Downscale the photo and retry."
            )
        image.load()
        # Honour camera orientation metadata so portrait shots are not fed sideways.
        return ImageOps.exif_transpose(image).convert("RGB")
    except ImageTooLargeError:
        raise
    except Exception as e:
        raise ValueError(f"Invalid image file or format: {e}")


def to_tensor(image: Image.Image, size: int) -> np.ndarray:
    """Nearest-resizes and normalizes one image into a float32 CHW tensor."""
    resized = image.resize((size, size), Image.Resampling.NEAREST)
    array = np.asarray(resized, dtype=np.float32) / 255.0
    normalized = (array - IMAGE_MEAN) / IMAGE_STD
    return np.ascontiguousarray(normalized.transpose(2, 0, 1))


def build_batch(images: Sequence[Image.Image], size: int) -> np.ndarray:
    """Stacks images into a float32 NCHW batch."""
    return np.stack([to_tensor(image, size) for image in images]).astype(np.float32)


def softmax(logits: np.ndarray) -> np.ndarray:
    """Numerically stable softmax over the last axis."""
    shifted = logits - np.max(logits, axis=-1, keepdims=True)
    exps = np.exp(shifted)
    return exps / np.sum(exps, axis=-1, keepdims=True)

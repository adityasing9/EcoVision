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
from PIL import Image

IMAGE_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGE_STD = np.array([0.47853944, 0.4732864, 0.47434163], dtype=np.float32)


def load_rgb_image(image_bytes: bytes) -> Image.Image:
    """Decodes an upload into an RGB image, rejecting anything Pillow cannot read."""
    try:
        image = Image.open(io.BytesIO(image_bytes))
        image.load()
    except Exception as e:
        raise ValueError(f"Invalid image file or format: {e}")
    return image.convert("RGB")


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

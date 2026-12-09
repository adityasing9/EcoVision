"""
EcoVision ML Architecture & Model Definitions.

Wraps the ONNX export of ``chriamue/bird-species-classifier`` (EfficientNet-B2,
525 avian species). ONNX Runtime keeps the service inside a 512MB instance,
which a PyTorch build of the same checkpoint cannot do.
"""

import logging
from typing import Optional

import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download

from app.ml.model_labels import MODEL_ID, NUM_MODEL_CLASSES

logger = logging.getLogger("ecovision.ml.model")

ONNX_FILENAME = "onnx/model.onnx"  # 260px, dynamic-batch export (matches training resolution)


class BirdSpeciesClassifier:
    """
    ONNX Runtime classifier for 525 bird species.

    ``predict`` returns raw logits aligned with ``app.ml.model_labels.MODEL_LABELS``.
    """

    def __init__(self, model_id: str = MODEL_ID, model_path: Optional[str] = None):
        self.model_id = model_id
        path = model_path or self._download(model_id)

        logger.info(f"Opening ONNX graph at {path}")
        self.session = ort.InferenceSession(path, providers=["CPUExecutionProvider"])

        model_input = self.session.get_inputs()[0]
        output = self.session.get_outputs()[0]
        self.input_name = model_input.name
        self.output_name = output.name
        self.input_size = int(model_input.shape[2])

        # The 260px export has a dynamic batch axis; a pinned one would force chunking.
        batch_dim = model_input.shape[0]
        self.max_batch = int(batch_dim) if isinstance(batch_dim, int) and batch_dim > 0 else None

        num_classes = int(output.shape[1])
        if num_classes != NUM_MODEL_CLASSES:
            raise ValueError(
                f"Graph exposes {num_classes} classes but the bundled label map defines "
                f"{NUM_MODEL_CLASSES}; predictions would be mislabelled."
            )

        logger.info(
            f"Classifier ready: EfficientNet-B2, {num_classes} species, "
            f"input {self.input_size}px."
        )

    @staticmethod
    def _download(model_id: str) -> str:
        logger.info(f"Fetching '{model_id}' ONNX export from the Hugging Face Hub...")
        return hf_hub_download(repo_id=model_id, filename=ONNX_FILENAME)

    def predict(self, batch: np.ndarray) -> np.ndarray:
        """Runs the graph on a float32 NCHW batch and returns float32 logits."""
        if self.max_batch is None or batch.shape[0] <= self.max_batch:
            return self.session.run([self.output_name], {self.input_name: batch})[0]

        chunks = [
            self.session.run([self.output_name], {self.input_name: batch[start : start + self.max_batch]})[0]
            for start in range(0, batch.shape[0], self.max_batch)
        ]
        return np.concatenate(chunks, axis=0)

    def describe(self) -> dict:
        return {
            "model_id": self.model_id,
            "architecture": "EfficientNet-B2",
            "runtime": "onnxruntime",
            "classes": NUM_MODEL_CLASSES,
            "input_size": self.input_size,
        }

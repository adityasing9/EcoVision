"""
OpenAI vision provider for bird identification.

Sends a downscaled JPEG to the Responses API and asks for a strictly schema-bound
identification, so the answer is machine-parseable instead of prose. The API key
is server-side only — it must never reach the browser bundle.
"""

import base64
import io
import json
import logging
import urllib.error
import urllib.request
from typing import Any, Dict, List

from PIL import Image

from app.ml.preprocessing import load_rgb_image

logger = logging.getLogger("ecovision.ml.openai")

OPENAI_RESPONSES_URL = "https://api.openai.com/v1/responses"

# Larger uploads add cost and latency without helping identification.
MAX_IMAGE_EDGE = 768
JPEG_QUALITY = 80

RESPONSE_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "is_bird": {"type": "boolean"},
        "species": {"type": "string"},
        "scientific_name": {"type": "string"},
        "confidence": {"type": "number"},
        "alternatives": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "species": {"type": "string"},
                    "confidence": {"type": "number"},
                },
                "required": ["species", "confidence"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["is_bird", "species", "scientific_name", "confidence", "alternatives"],
    "additionalProperties": False,
}

INSTRUCTIONS = (
    "You are an ornithologist performing species identification from a single field photograph. "
    "Name the single most likely bird species, its scientific name, and a calibrated confidence "
    "between 0 and 1 that reflects how certain you are. Add up to four plausible alternatives with "
    "lower confidences. If the photograph does not contain a bird, set is_bird to false, leave "
    "species and scientific_name empty, and set confidence to 0. Never invent a species you cannot "
    "see; an honest lower confidence is better than a wrong certainty."
)


def prepare_image(image_bytes: bytes) -> bytes:
    """
    Validates, downscales and re-encodes the upload.

    Decoding goes through load_rgb_image so the same 30MP budget, EXIF handling
    and corrupt-file rejection apply to this provider as to the local model.
    """
    rgb = load_rgb_image(image_bytes)
    rgb.thumbnail((MAX_IMAGE_EDGE, MAX_IMAGE_EDGE), Image.Resampling.LANCZOS)
    buffer = io.BytesIO()
    rgb.save(buffer, format="JPEG", quality=JPEG_QUALITY, optimize=True)
    return buffer.getvalue()


class OpenAIBirdClassifier:
    """Vision provider backed by the OpenAI Responses API."""

    def __init__(self, api_key: str, model: str = "gpt-6-luna", timeout: float = 60.0):
        if not api_key:
            raise ValueError("OPENAI_API_KEY is required for the openai provider.")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def _post(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        request = urllib.request.Request(
            OPENAI_RESPONSES_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            detail = error.read()[:400].decode("utf-8", errors="replace")
            raise RuntimeError(f"OpenAI API error {error.code}: {detail}")
        except urllib.error.URLError as error:
            raise RuntimeError(f"OpenAI API unreachable: {error.reason}")

    @staticmethod
    def _extract_json(response: Dict[str, Any]) -> Dict[str, Any]:
        text = response.get("output_text")
        if not text:
            for item in response.get("output", []):
                for content in item.get("content", []):
                    if content.get("type") == "output_text":
                        text = content.get("text")
        if not text:
            raise RuntimeError("OpenAI response contained no output text.")
        return json.loads(text)

    def identify(self, image_bytes: bytes) -> Dict[str, Any]:
        prepared = prepare_image(image_bytes)
        encoded = base64.b64encode(prepared).decode("ascii")

        payload = {
            "model": self.model,
            "input": [
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": INSTRUCTIONS},
                        {"type": "input_image", "image_url": f"data:image/jpeg;base64,{encoded}"},
                    ],
                }
            ],
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "bird_identification",
                    "strict": True,
                    "schema": RESPONSE_SCHEMA,
                }
            },
        }

        raw = self._extract_json(self._post(payload))
        logger.info(
            f"OpenAI {self.model} -> {raw.get('species')!r} "
            f"({raw.get('confidence')}) is_bird={raw.get('is_bird')}"
        )
        return raw

    @staticmethod
    def ranked(raw: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Normalises the model payload into a descending list of {species, confidence}."""
        entries: List[Dict[str, Any]] = []
        if raw.get("species"):
            entries.append(
                {
                    "species": raw.get("species", ""),
                    "scientific_name": raw.get("scientific_name", ""),
                    "confidence": float(raw.get("confidence") or 0.0),
                }
            )
        for alternative in raw.get("alternatives", []) or []:
            if alternative.get("species"):
                entries.append(
                    {
                        "species": alternative.get("species", ""),
                        "scientific_name": "",
                        "confidence": float(alternative.get("confidence") or 0.0),
                    }
                )
        entries.sort(key=lambda item: item["confidence"], reverse=True)
        return entries

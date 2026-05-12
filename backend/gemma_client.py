"""Thin wrapper around mlx-vlm for ClaimMate. Loads Gemma 4 once at startup."""
from __future__ import annotations

import json
import re
import tempfile
import time
from pathlib import Path
from typing import Any

from PIL import Image
from mlx_vlm import apply_chat_template, generate, load
from mlx_vlm.utils import load_config


DEFAULT_MODEL = "mlx-community/gemma-4-e4b-it-4bit"


class GemmaClient:
    def __init__(self, model_id: str = DEFAULT_MODEL):
        self.model_id = model_id
        self.model = None
        self.processor = None
        self.config = None
        self._loaded = False

    def warmup(self) -> dict[str, Any]:
        t0 = time.time()
        self.model, self.processor = load(self.model_id)
        self.config = load_config(self.model_id)
        self._loaded = True
        return {"loaded_in_s": round(time.time() - t0, 2), "model_id": self.model_id}

    def _save_image_to_tmp(self, image: Image.Image | str | bytes) -> str:
        if isinstance(image, str):
            return image
        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        if isinstance(image, bytes):
            tmp.write(image)
            tmp.close()
        else:
            image.save(tmp.name)
        return tmp.name

    def generate_from_image(
        self,
        image: Image.Image | str | bytes,
        prompt: str,
        max_tokens: int = 1500,
        temperature: float = 0.2,
    ) -> dict[str, Any]:
        if not self._loaded:
            raise RuntimeError("Model not loaded. Call warmup() first.")

        image_path = self._save_image_to_tmp(image)
        formatted = apply_chat_template(
            self.processor, self.config, prompt, num_images=1
        )
        t0 = time.time()
        result = generate(
            self.model,
            self.processor,
            formatted,
            image=image_path,
            max_tokens=max_tokens,
            temp=temperature,
            verbose=False,
        )
        return {
            "text": result.text,
            "generation_tokens": result.generation_tokens,
            "prompt_tokens": result.prompt_tokens,
            "generation_tps": round(result.generation_tps, 1),
            "wall_s": round(time.time() - t0, 2),
        }

    def generate_text(
        self,
        prompt: str,
        max_tokens: int = 700,
        temperature: float = 0.3,
    ) -> dict[str, Any]:
        if not self._loaded:
            raise RuntimeError("Model not loaded. Call warmup() first.")
        formatted = apply_chat_template(
            self.processor, self.config, prompt, num_images=0
        )
        t0 = time.time()
        result = generate(
            self.model,
            self.processor,
            formatted,
            max_tokens=max_tokens,
            temp=temperature,
            verbose=False,
        )
        return {
            "text": result.text,
            "generation_tokens": result.generation_tokens,
            "prompt_tokens": result.prompt_tokens,
            "generation_tps": round(result.generation_tps, 1),
            "wall_s": round(time.time() - t0, 2),
        }


_JSON_FENCE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)


def extract_json(text: str) -> dict[str, Any]:
    """Pull the first JSON object out of model output, tolerating fences and prose."""
    text = text.strip()
    m = _JSON_FENCE.search(text)
    if m:
        text = m.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError(f"No JSON object found in: {text[:200]}")
    candidate = text[start : end + 1]
    return json.loads(candidate)

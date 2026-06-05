"""Shared Ideogram 4 FP8 inference engine."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

# Download gated weights into ./model (project-local Hugging Face cache).
MODEL_DIR = Path(__file__).resolve().parent / "model"
MODEL_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HF_HOME", str(MODEL_DIR))
os.environ.setdefault("HUGGINGFACE_HUB_CACHE", str(MODEL_DIR / "hub"))

_env_path = MODEL_DIR.parent / ".env"
if _env_path.exists():
    for line in _env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))

import gradio as gr
import torch
from ideogram4 import PRESETS, Ideogram4Pipeline, Ideogram4PipelineConfig
from ideogram4.caption_verifier import CaptionVerifier
from PIL import Image

WEIGHTS_REPO = "ideogram-ai/ideogram-4-fp8"
MODEL_CACHE_DIR = Path(os.environ["HUGGINGFACE_HUB_CACHE"])
VERIFIER = CaptionVerifier()


def get_model_dir() -> str:
    return str(MODEL_DIR.resolve())

_pipe: Ideogram4Pipeline | None = None
_device_info: str = ""


def pick_device() -> str:
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"


def get_device_info() -> str:
    return _device_info or _build_device_info()


def _build_device_info() -> str:
    device = pick_device()
    if device == "cuda":
        name = torch.cuda.get_device_name(0)
        vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)
        return f"cuda — {name} ({vram_gb:.1f} GB)"
    return "cpu"


def get_pipeline() -> Ideogram4Pipeline:
    global _pipe, _device_info
    if _pipe is None:
        _device_info = _build_device_info()
        device = pick_device()
        _pipe = Ideogram4Pipeline.from_pretrained(
            config=Ideogram4PipelineConfig(weights_repo=WEIGHTS_REPO),
            device=device,
            dtype=torch.bfloat16,
        )
    return _pipe


def validate_resolution(width: int, height: int) -> tuple[int, int]:
    width = max(256, min(2048, int(width)))
    height = max(256, min(2048, int(height)))
    width = (width // 16) * 16
    height = (height // 16) * 16
    ratio = max(width / height, height / width)
    if ratio > 6:
        raise gr.Error(f"Aspect ratio too extreme ({width}x{height}). Max ratio is 6:1.")
    return width, height


def serialize_caption(caption_dict: dict[str, Any]) -> str:
    return json.dumps(caption_dict, separators=(",", ":"), ensure_ascii=False)


def verify_caption(caption_dict: dict[str, Any]) -> list[str]:
    return VERIFIER.verify_raw(serialize_caption(caption_dict))


def verify_caption_json(caption_json: str) -> list[str]:
    return VERIFIER.verify_raw(caption_json)


def parse_caption_json(caption_json: str) -> dict[str, Any]:
    try:
        parsed = json.loads(caption_json)
    except json.JSONDecodeError as exc:
        raise gr.Error(f"Invalid JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise gr.Error("Caption must be a JSON object.")
    return parsed


def generate(
    caption_dict: dict[str, Any],
    width: int,
    height: int,
    preset_name: str,
    seed: int | None,
    progress: gr.Progress | None = None,
) -> Image.Image:
    issues = verify_caption(caption_dict)
    if issues:
        raise gr.Error("Caption issues:\n" + "\n".join(issues))

    width, height = validate_resolution(width, height)
    preset = PRESETS[preset_name]
    caption_json = serialize_caption(caption_dict)

    if progress is not None:
        progress(0.05, desc="Loading pipeline...")
    pipe = get_pipeline()

    if progress is not None:
        progress(0.1, desc="Generating image...")

    try:
        images = pipe(
            caption_json,
            height=height,
            width=width,
            num_steps=preset.num_steps,
            guidance_schedule=preset.guidance_schedule,
            mu=preset.mu,
            std=preset.std,
            seed=seed,
            raise_on_caption_issues=True,
        )
    except RuntimeError as exc:
        msg = str(exc)
        if "out of memory" in msg.lower() or "oom" in msg.lower():
            raise gr.Error(
                "GPU out of memory. Try a lower resolution or use CPU."
            ) from exc
        raise gr.Error(f"Generation failed: {msg}") from exc

    if progress is not None:
        progress(1.0, desc="Done")

    image = images[0]
    if _is_safety_blocked(image):
        raise gr.Error("Image blocked by safety filter.")
    return image


def _is_safety_blocked(image: Image.Image) -> bool:
    """Detect the near-uniform gray safety-filter output."""
    if image.mode != "RGB":
        image = image.convert("RGB")
    pixels = list(image.getdata())
    if len(pixels) < 100:
        return False
    sample = pixels[:: max(1, len(pixels) // 500)]
    avg_r = sum(p[0] for p in sample) / len(sample)
    avg_g = sum(p[1] for p in sample) / len(sample)
    avg_b = sum(p[2] for p in sample) / len(sample)
    variance = sum(
        (p[0] - avg_r) ** 2 + (p[1] - avg_g) ** 2 + (p[2] - avg_b) ** 2
        for p in sample
    ) / len(sample)
    is_gray = abs(avg_r - avg_g) < 15 and abs(avg_g - avg_b) < 15
    is_uniform = variance < 200
    is_mid_gray = 100 < avg_r < 180
    return is_gray and is_uniform and is_mid_gray

# ComposePad

**Local studio for Ideogram 4** — generate images with structured JSON prompts and bounding-box layout control, powered by [Ideogram 4 FP8](https://huggingface.co/ideogram-ai/ideogram-4-fp8) on your own hardware.

Two workspaces:

- **Prompt Editor** — paste or edit structured JSON captions and generate
- **Layout Canvas** — draw bounding boxes, assign per-region prompts, and generate

## Prerequisites

1. **[uv](https://docs.astral.sh/uv/)** installed (`uv --version`).
2. **Accept the Hugging Face gate** at [ideogram-ai/ideogram-4-fp8](https://huggingface.co/ideogram-ai/ideogram-4-fp8) (click "Agree and access repository" while logged in).
3. **Authenticate with Hugging Face** (required — without this you get a 401 error):
   ```bash
   uv run hf auth login
   ```
   Or set a token: `set HF_TOKEN=hf_your_token_here` (Windows) / `export HF_TOKEN=hf_...` (Linux/macOS).

## Install (uv)

From the project root:

```bash
uv sync
```

This creates a `.venv`, installs CUDA 12.6 PyTorch from the official [cu126 wheel index](https://download.pytorch.org/whl/cu126), and all app dependencies. This matches a CUDA 12.6 toolkit install (`nvcc --version`). The FP8 model needs ~13 GB VRAM — comfortable on a 16 GB GPU such as an RTX 4080 Super.

To verify CUDA is detected after install:

```bash
uv run python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'cpu')"
```

## Run

```bash
uv run python app.py
# or
uv run composepad
```

ComposePad loads ~13 GB FP8 weights on first launch (or first Generate click). Device priority: **CUDA → CPU**.

## Model download location

Weights are cached **inside the project** at:

```
./model/hub/models--ideogram-ai--ideogram-4-fp8/
```

This is configured in `inference.py` via `HF_HOME` / `HUGGINGFACE_HUB_CACHE`. The `model/` folder is gitignored (~13 GB).

## Hardware notes

| Hardware | Notes |
|----------|-------|
| **NVIDIA RTX 4080 Super (16 GB)** | Recommended. FP8 fits in VRAM; use 1024² or 1536² comfortably. |
| **AMD ROCm** | ROCm PyTorch exposes `torch.cuda`; same code path. |
| **CPU** | Works with fp8 but very slow (5–10+ min at 1024²). |

## Caption format

Ideogram 4 expects structured JSON captions. See the [official prompting guide](https://github.com/ideogram-oss/ideogram4/blob/main/docs/prompting.md). Bounding boxes use `[y_min, x_min, y_max, x_max]` in normalized 0–1000 coordinates.

## Docker

Requires [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html) on the host.

1. Copy the environment template and set your token + CUDA/PyTorch versions:

   ```bash
   cp .env.example .env
   ```

2. Build and run (build args are read from `.env`):

   ```bash
   docker compose build
   docker compose up
   ```

3. Open http://localhost:7860

### Build-time variables (in `.env`)

| Variable | Default | Purpose |
|----------|---------|---------|
| `CUDA_VERSION` | `12.6.0` | `nvidia/cuda` base image tag |
| `TORCH_CUDA` | `cu126` | PyTorch wheel index (`cu126`, `cu128`, …) |
| `TORCH_VERSION` | `2.12.0` | PyTorch version to install |
| `PYTHON_VERSION` | `3.12` | Python in the container |

Example for CUDA 12.6 host + matching PyTorch:

```env
CUDA_VERSION=12.6.0
TORCH_CUDA=cu126
TORCH_VERSION=2.12.0
```

Rebuild after changing build args: `docker compose build --no-cache`

### Runtime

- `HF_TOKEN` — Hugging Face read token (gated model download)
- `GRADIO_SERVER_PORT` — exposed port (default `7860`)
- `./model` is mounted as a volume (weights persist across restarts)

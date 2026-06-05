# Build-time CUDA / PyTorch selection (override via .env → docker compose build args)
ARG CUDA_VERSION=12.6.0
ARG TORCH_CUDA=cu126
ARG TORCH_VERSION=2.12.0
ARG PYTHON_VERSION=3.12

FROM nvidia/cuda:${CUDA_VERSION}-cudnn-runtime-ubuntu22.04

ARG TORCH_CUDA
ARG TORCH_VERSION
ARG PYTHON_VERSION

LABEL org.opencontainers.image.title="ComposePad" \
      org.opencontainers.image.description="Local studio for Ideogram 4 with JSON prompts and layout canvas"

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/model \
    HUGGINGFACE_HUB_CACHE=/app/model/hub \
    GRADIO_SERVER_NAME=0.0.0.0 \
    GRADIO_SERVER_PORT=7860

WORKDIR /app

# Python + build tools (ideogram-4 is installed from git)
RUN apt-get update && apt-get install -y --no-install-recommends \
    software-properties-common \
    git \
    curl \
    ca-certificates \
    && add-apt-repository -y ppa:deadsnakes/ppa \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
    python${PYTHON_VERSION} \
    python${PYTHON_VERSION}-venv \
    python${PYTHON_VERSION}-dev \
    && ln -sf /usr/bin/python${PYTHON_VERSION} /usr/bin/python \
    && ln -sf /usr/bin/python${PYTHON_VERSION} /usr/bin/python3 \
    && python -m ensurepip --upgrade \
    && python -m pip install --upgrade pip \
    && rm -rf /var/lib/apt/lists/*

# PyTorch first (CUDA wheel index is selected at build time)
RUN python -m pip install \
    "torch==${TORCH_VERSION}" \
    --index-url "https://download.pytorch.org/whl/${TORCH_CUDA}"

# Application dependencies (torch already satisfied)
RUN python -m pip install \
    "ideogram-4 @ git+https://github.com/ideogram-oss/ideogram4.git" \
    "gradio>=5.0" \
    "gradio-image-annotation>=0.5.0" \
    "pillow" \
    "numpy"

COPY app.py main.py brand.py inference.py caption_builder.py caption_templates.py ./
COPY assets ./assets

RUN mkdir -p /app/model

EXPOSE 7860

CMD ["python", "app.py"]

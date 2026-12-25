FROM python:3.11-slim
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    libreoffice-writer libreoffice-impress fonts-liberation fonts-dejavu-core \
    ffmpeg \
    tesseract-ocr tesseract-ocr-eng tesseract-ocr-vie && \
    rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch

COPY pyproject.toml .
ARG ENABLE_ONNX=false
# Resolve dependencies before copying source so edits reuse the heavy layers.
RUN python - <<'PY'
import os, subprocess, sys, tomllib
with open("pyproject.toml", "rb") as config:
    project = tomllib.load(config)["project"]
deps = project["dependencies"]
if os.environ["ENABLE_ONNX"].lower() in ("1", "true", "yes"):
    deps.extend(project["optional-dependencies"]["onnx-cpu"])
subprocess.check_call([sys.executable, "-m", "pip", "install", "--no-cache-dir", *deps])
PY

COPY app ./app

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

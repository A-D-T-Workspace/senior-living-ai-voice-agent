FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/root/.cache/huggingface

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libportaudio2 \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-lock.txt requirements-docker.txt ./

RUN pip install --upgrade pip && \
    pip install -r requirements-docker.txt

COPY src ./src
COPY configs ./configs

RUN mkdir -p /app/data /root/.cache/huggingface

CMD ["python", "-m", "src.agent.worker", "start"]

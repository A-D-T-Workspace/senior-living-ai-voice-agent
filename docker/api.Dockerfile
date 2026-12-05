FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libportaudio2 \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-lock.txt requirements-docker.txt ./

RUN pip install --upgrade pip && \
    pip install -r requirements-docker.txt

COPY src ./src
COPY static ./static
COPY configs ./configs

RUN mkdir -p /app/data

EXPOSE 8000

CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

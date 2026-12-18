# infrastructure/docker/ai/gliner/Dockerfile
FROM python:3.11-slim

ARG GLINER_MODEL_ID=urchade/gliner_multi-v2.1

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/data \
    HF_HUB_DISABLE_XET=1 \
    GLINER_MODEL_ID=${GLINER_MODEL_ID}

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir \
    --extra-index-url https://download.pytorch.org/whl/cpu \
    "torch>=2.3,<2.14" \
    "transformers<4.50" \
    gliner \
    tiktoken \
    fastapi \
    "uvicorn[standard]"

COPY infrastructure/docker/ai/gliner/app.py /app/app.py

EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
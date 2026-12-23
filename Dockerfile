# Stage 1: Build the React Frontend (Node 22 LTS satisfies Vite 8 engine requirements)
FROM node:22-slim AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci || npm install
COPY frontend/ ./
RUN npm run build

# Stage 2: Lightweight Python Backend (set --build-arg INSTALL_AI=true for optional PyTorch/Transformers)
FROM python:3.11-slim
WORKDIR /app

ARG INSTALL_AI=false

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user (UID 1000 matches standard Linux host user for bind-mounted volumes)
RUN useradd --create-home --uid 1000 --shell /bin/bash appuser

COPY requirements.txt requirements-ai.txt verify_packages.py ./
RUN python -m pip install --no-cache-dir --upgrade pip && \
    if [ "$INSTALL_AI" = "true" ]; then \
        pip install --no-cache-dir -r requirements-ai.txt; \
    else \
        pip install --no-cache-dir -r requirements.txt; \
    fi

# Copy backend, data, SRD dataset required by backend/character_builder.py, scripts, and compiled frontend
COPY backend/ ./backend/
COPY data/ ./data/
COPY scripts/ ./scripts/
COPY run_app.py train_lora.py ./
COPY frontend/src/data/srdRemasterData.json ./frontend/src/data/srdRemasterData.json
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

RUN mkdir -p /app/data /app/models && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

ENV PYTHONUNBUFFERED=1
ENV HOST=0.0.0.0
ENV PORT=8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -fsS "http://127.0.0.1:${PORT:-8000}/api/health" || exit 1

CMD ["python", "run_app.py"]

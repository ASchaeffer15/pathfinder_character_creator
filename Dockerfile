# Stage 1: Build the React Frontend
FROM node:20-slim AS frontend-builder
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

COPY requirements.txt requirements-ai.txt verify_packages.py ./
RUN python -m pip install --no-cache-dir --upgrade pip && \
    if [ "$INSTALL_AI" = "true" ]; then \
        pip install --no-cache-dir -r requirements-ai.txt; \
    else \
        pip install --no-cache-dir -r requirements.txt; \
    fi

# Copy backend, data, scripts, and compiled frontend
COPY backend/ ./backend/
COPY data/ ./data/
COPY scripts/ ./scripts/
COPY run_app.py train_lora.py ./
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

EXPOSE 8000

ENV PYTHONUNBUFFERED=1
ENV HOST=0.0.0.0
ENV PORT=8000

CMD ["python", "run_app.py"]

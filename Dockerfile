# Single-service build: one image, one process, one URL.
# Stage 1 builds the React frontend. Stage 2 is the FastAPI backend, which
# serves both the API (under /api) and the built frontend (everything else)
# from the same port — see backend/main.py's static-file section.
#
# Build from the REPO ROOT (this file's directory), not from backend/ or
# frontend/ individually:
#   docker build -t stadium-guardian .
#   docker run -p 8000:8000 stadium-guardian
#
# No VITE_API_BASE_URL build arg is needed for this path — the frontend
# calls the API via a same-origin relative "/api" path.

# ---- Stage 1: build the frontend ----
FROM node:20-slim AS frontend-build
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- Stage 2: backend, serving the built frontend too ----
FROM python:3.11-slim
WORKDIR /app

RUN apt-get update && apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .
RUN mkdir -p /app/data

# The frontend's compiled output lands where main.py expects it
# (backend/static — see STATIC_DIR in main.py). When this directory is
# present, the app serves the frontend; main.py degrades gracefully to
# API-only mode if it's ever absent (e.g. local `uvicorn main:app` without
# this Docker build).
COPY --from=frontend-build /frontend/dist ./static

ENV PORT=8000
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -f "http://localhost:${PORT}/api/health" || exit 1

CMD uvicorn main:app --host 0.0.0.0 --port ${PORT}

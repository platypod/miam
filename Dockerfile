# --- Frontend build (same output for every platform, so built once) ---
FROM --platform=$BUILDPLATFORM node:22-slim AS frontend
WORKDIR /frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# --- App ---
FROM python:3.13-slim
LABEL org.opencontainers.image.source=https://github.com/platypod/miam
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY migrations/ ./migrations/
COPY src/ ./src/
COPY --from=frontend /frontend/dist ./frontend/dist

ARG VERSION=dev
RUN mkdir /data && chown 1000:1000 /data
ENV VERSION=$VERSION DATA_DIR=/data PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER 1000:1000
EXPOSE 8080
# One process: the sign-in rate limit and live updates are kept in memory.
# An empty host listens on IPv4 and IPv6: "localhost" is often IPv6 first.
# Open screens keep a connection for live updates: do not wait for them when stopping.
CMD ["uvicorn", "main:app", "--app-dir", "src", "--host", "", "--port", "8080", "--no-access-log", \
     "--timeout-graceful-shutdown", "3"]

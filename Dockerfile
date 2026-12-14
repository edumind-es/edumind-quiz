# EDUmind Quiz — una sola imagen: el backend sirve también el frontend compilado.
# Construir:  docker compose build      Arrancar:  docker compose up -d
# Guía completa en docs/INSTALACION.md

# --- 1) Compilar el frontend ---------------------------------------------------
FROM node:22-slim AS frontend
WORKDIR /src
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# --- 2) Imagen final -----------------------------------------------------------
FROM python:3.12-slim

LABEL org.opencontainers.image.title="EDUmind Quiz" \
      org.opencontainers.image.description="Quiz educativo en el que el alumnado escribe las preguntas. Sin datos del alumnado." \
      org.opencontainers.image.source="https://github.com/edumind-es/edumind-quiz" \
      org.opencontainers.image.licenses="AGPL-3.0-or-later OR EUPL-1.2" \
      org.opencontainers.image.authors="Luis Vilela Acuña <contacto@edumind.es>"

# DATA_DIR: ahí viven la base de datos, las copias y la clave secreta (un volumen).
# FRONTEND_DIR: el frontend compilado en el paso anterior.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATA_DIR=/data \
    FRONTEND_DIR=/app/frontend

# La app no se ejecuta como root: usuario propio, sin shell, dueño solo de /data
RUN useradd --system --uid 10001 --home-dir /app --shell /usr/sbin/nologin quiz \
    && mkdir -p /app /data \
    && chown quiz:quiz /data

WORKDIR /app/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
COPY --from=frontend /src/dist /app/frontend

USER quiz
VOLUME /data
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4).status == 200 else 1)"]

# --proxy-headers: detrás de un proxy, la IP del cliente sale de X-Forwarded-For
# (solo se cree a los proxies indicados en FORWARDED_ALLOW_IPS).
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log", "--proxy-headers"]

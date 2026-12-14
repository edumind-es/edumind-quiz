# edumind_quiz — Quiz educativo EDUmind

## Qué es
App de quiz educativo. Estructura mínima: backend + frontend + Docker.

## Estructura clave
- backend/ → API backend
- frontend/ → Frontend
- docker-compose.yml → orquestación
- edumind_quiz_backend.service → systemd service

## Comandos
- Dev: ver README en backend/ y frontend/
- Instalar con Docker: `docker compose up -d --build` (ver docs/INSTALACION.md)
- quiz.edumind.es no usa Docker: systemd + nginx. Deploy siempre con confirmación

## NO hacer
- No deploy sin confirmación
- No tocar .env sin avisar

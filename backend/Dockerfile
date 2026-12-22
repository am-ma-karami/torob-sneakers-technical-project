FROM node:22-alpine AS web-shell
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend ./
RUN npm run build

FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 SEMANTIC_REQUIRED=true
WORKDIR /app
ENV PYTHONPATH=/app/backend
COPY requirements.lock requirements-embeddings.lock pyproject.toml alembic.ini ./
RUN pip install --no-cache-dir -r requirements.lock -r requirements-embeddings.lock && pip check
COPY backend ./backend
COPY --from=web-shell /web/dist/index.html ./frontend/dist/index.html
RUN pip install --no-cache-dir --no-deps . && useradd --uid 10001 --create-home rad && mkdir -p /app/.local/store-refresh && chown -R rad:rad /app/.local
USER rad
EXPOSE 8000
CMD ["sh", "-c", "DATABASE_URL=\"${MIGRATION_DATABASE_URL:-$DATABASE_URL}\" alembic upgrade head && unset MIGRATION_DATABASE_URL && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --no-access-log --no-proxy-headers"]

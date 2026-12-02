FROM node:22-alpine AS frontend
WORKDIR /build
COPY frontend/ ./
RUN npm install --no-audit --no-fund && npm run build
FROM python:3.12-slim
WORKDIR /app
COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt
COPY api.py engine.py semantic.py optimizer.py analytics.py ai_service.py coach.py interview.py security.py accounts.py library.py quotas.py pdf_extract.py ./
COPY --from=frontend /build/dist ./frontend/dist
COPY --from=frontend /build/package.json ./frontend/package.json
RUN groupadd --system appuser && useradd --system --gid appuser --no-create-home appuser
USER appuser
EXPOSE 8000
CMD ["sh","-c","uvicorn api:app --host 0.0.0.0 --port ${PORT:-8000} --limit-concurrency 12 --timeout-keep-alive 5 --no-access-log"]

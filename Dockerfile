# Official Docker images, from the public mirror: Docker Hub often limits shared build machines.
FROM public.ecr.aws/docker/library/node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM public.ecr.aws/docker/library/python:3.13-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-hin \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /srv/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/scripts/get_speech_models.py ./scripts/
RUN python scripts/get_speech_models.py
COPY backend/app ./app
COPY backend/data ./data
COPY --from=web /web/dist /srv/frontend/dist
RUN useradd --create-home prasthan && mkdir /data && chown prasthan /data
USER prasthan
ENV APP_ENV=production DATABASE_URL=sqlite:////data/prasthan.db PORT=8000
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import os,urllib.request as u; u.urlopen(f'http://localhost:{os.environ[\"PORT\"]}/api/health')"
# One worker on purpose: the alert watcher runs inside it. Access logs stay off.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port $PORT --no-access-log --proxy-headers"]

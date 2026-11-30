FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY src/frontend/package.json src/frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY src/frontend/ ./
RUN npm run build

FROM python:3.12-slim-bookworm AS python-base
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /opt/tutorials/src
RUN groupadd --gid 10001 learner && useradd --uid 10001 --gid learner --no-create-home learner
ENV INSTALLED_COURSES_DIR=/var/lib/stack-atlas/library
RUN install -d -o learner -g learner -m 0755 /var/lib/stack-atlas/library

FROM python-base AS publication
COPY src/courses/ courses/
COPY src/catalog-site/ catalog-site/
COPY src/publish_catalog.py ./
RUN python publish_catalog.py --output /opt/catalog

FROM python-base AS runner
COPY src/runners/requirements.txt /tmp/runner-requirements.txt
RUN pip install --no-cache-dir -r /tmp/runner-requirements.txt
COPY src/runners/ runners/
COPY src/courses/*.py courses/
COPY src/courses/langchain-python/ courses/langchain-python/
USER learner
CMD ["python", "runners/server.py"]

FROM python-base AS web
ENV APP_DATA_DIR=/data FRONTEND_DIR=/opt/frontend
COPY src/requirements-web.txt /tmp/web-requirements.txt
RUN pip install --no-cache-dir -r /tmp/web-requirements.txt && install -d -o learner -g learner -m 0700 /data
COPY src/manage.py ./
COPY src/app/ app/
COPY src/courses/*.py courses/
COPY src/courses/langchain-python/ courses/langchain-python/
COPY --from=publication /opt/catalog/ /opt/catalog/
COPY --from=frontend /build/dist/ /opt/frontend/
USER learner
CMD ["sh", "-c", "python manage.py migrate --noinput && exec gunicorn app.wsgi:application --bind 0.0.0.0:8000 --workers 2 --threads 4 --worker-tmp-dir /tmp --no-control-socket"]

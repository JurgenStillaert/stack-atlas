FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY src/frontend/package.json src/frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY src/frontend/ ./
RUN npm exec -- vite build pytorch-preview --outDir dist

FROM python:3.12-slim-bookworm AS downloads
WORKDIR /runner
COPY preview/runner/Dockerfile preview/runner/compose.yaml preview/runner/server.py preview/runner/exercise.py ./
RUN python -m zipfile -c /stack-atlas-pytorch-runner.zip Dockerfile compose.yaml server.py exercise.py

FROM nginx:stable-alpine
COPY preview/nginx.conf /etc/nginx/nginx.conf
COPY --from=frontend /build/pytorch-preview/dist/ /srv/stack-atlas/
COPY --from=downloads /stack-atlas-pytorch-runner.zip /srv/stack-atlas/downloads/
USER nginx
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=3s CMD ["wget", "-q", "-O", "/dev/null", "http://127.0.0.1:8080/health"]
ENTRYPOINT ["nginx", "-g", "daemon off;"]

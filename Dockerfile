# syntax=docker/dockerfile:1
#
# Single deployable image: the FastAPI backend serves the built React frontend (D-015). The same image runs in every
# environment (see environments/); only configuration differs.

# --- Frontend build ---------------------------------------------------------------------------------------------------
FROM kubasejdak/node:22-26.04 AS frontend

# nvm activates node only under bash, not under the default sh.
SHELL ["/bin/bash", "-c"]

RUN mkdir /home/ubuntu/frontend
WORKDIR /home/ubuntu/frontend

# Dependencies first, so source changes do not reinstall them.
COPY --chown=ubuntu:ubuntu frontend/package.json frontend/package-lock.json ./
RUN . ~/.nvm/nvm.sh && npm ci --no-audit

COPY --chown=ubuntu:ubuntu frontend/ ./
RUN . ~/.nvm/nvm.sh && npm run build

# --- Runtime ----------------------------------------------------------------------------------------------------------
FROM kubasejdak/python:3.14-26.04 AS runtime

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv

RUN sudo mkdir -p /app /opt/venv /data && \
    sudo chown ${USER}:${USER} /app /opt/venv /data

WORKDIR /app

COPY --chown=ubuntu:ubuntu backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY --chown=ubuntu:ubuntu backend/src ./src
RUN uv sync --frozen --no-dev --no-editable

COPY --from=frontend --chown=ubuntu:ubuntu /home/ubuntu/frontend/dist /app/static
COPY --chown=ubuntu:ubuntu CHANGELOG.md /app/CHANGELOG.md

ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    TOC_ENV=production \
    TOC_WORKSPACE_DIR=/data \
    TOC_FRONTEND_DIST_DIR=/app/static \
    TOC_CHANGELOG_PATH=/app/CHANGELOG.md

# The version shown in the UI: output of `git describe --tags --long --dirty --always` (`just up` passes it; the image
# has no git history). Declared last so a new version does not invalidate earlier layers.
ARG TOC_VERSION=
ENV TOC_VERSION=$TOC_VERSION

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -fsS -o /dev/null http://localhost:8000/api/openapi.json || exit 1
CMD ["uvicorn", "toc.main:app_factory", "--factory", "--host", "0.0.0.0", "--port", "8000"]

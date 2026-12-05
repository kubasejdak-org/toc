FROM kubasejdak/python:3.14-26.04

# Settings.
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy
ENV UV_PYTHON_DOWNLOADS=never
ENV UV_PROJECT_ENVIRONMENT=/opt/venv

# Create application directories.
RUN sudo mkdir -p /app /opt/venv /data && \
    sudo chown ${USER}:${USER} /app /opt/venv /data

WORKDIR /app

# Install dependencies (separate layer, so source changes do not reinstall them).
COPY --chown=ubuntu:ubuntu backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Install application.
COPY --chown=ubuntu:ubuntu backend/src ./src
RUN uv sync --frozen --no-dev --no-editable

ENV PATH=/opt/venv/bin:$PATH
ENV PYTHONUNBUFFERED=1
ENV TOC_ENV=production
ENV TOC_WORKSPACE_DIR=/data

EXPOSE 8000
CMD ["uvicorn", "toc.main:app_factory", "--factory", "--host", "0.0.0.0", "--port", "8000"]

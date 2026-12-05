# Single command surface for development, CI and verification. Run `just` to list recipes.

set shell := ["bash", "-euo", "pipefail", "-c"]

default:
    @just --list

# Install all dependencies (backend, frontend, e2e).
setup:
    cd backend && uv sync
    cd frontend && npm ci
    cd e2e && npm ci

# Run backend (port 8000) and Vite (port 5173) with hot reload. Development auth bypass is enabled here only.
dev:
    #!/usr/bin/env bash
    set -euo pipefail
    trap 'kill 0' EXIT
    (cd backend && TOC_ENV=development TOC_DEV_AUTH_BYPASS=true TOC_WORKSPACE_DIR="${TOC_WORKSPACE_DIR:-../workspace}" \
        uv run uvicorn toc.main:app_factory --factory --reload --host 0.0.0.0 --port 8000) &
    (cd frontend && npm run dev) &
    wait

# Run the backend with the debugpy listener on port 5678 (attach from VS Code).
dev-backend-debug:
    cd backend && TOC_ENV=development TOC_DEV_AUTH_BYPASS=true TOC_WORKSPACE_DIR="${TOC_WORKSPACE_DIR:-../workspace}" \
        uv run python -m debugpy --listen 0.0.0.0:5678 \
        -m uvicorn toc.main:app_factory --factory --reload --host 0.0.0.0 --port 8000

lint: lint-backend lint-frontend lint-docs

lint-backend:
    cd backend && uv run ruff format --check . && uv run ruff check . && uv run mypy

lint-frontend:
    cd frontend && npm run lint && npm run typecheck && npm run format:check

lint-docs:
    npx --yes prettier@3 --check "*.md" "docs/**/*.md"

# Apply automatic formatting everywhere.
format:
    cd backend && uv run ruff format . && uv run ruff check --fix .
    cd frontend && npm run format
    cd e2e && npx prettier --write .

test: test-backend test-frontend

test-backend:
    cd backend && uv run pytest -q

test-frontend:
    cd frontend && npm test

# Browser smoke tests (starts backend and Vite itself).
e2e:
    cd e2e && npx playwright test

# Everything CI runs, except image builds.
check: lint test e2e

# Build production images without pushing them.
docker-build:
    docker compose -f deploy/compose.yaml build

# Start the production-style stack locally (UI on http://localhost:8080).
compose-up:
    mkdir -p data
    docker compose -f deploy/compose.yaml up --build

compose-down:
    docker compose -f deploy/compose.yaml down

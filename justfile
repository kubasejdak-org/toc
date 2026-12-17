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

# Everything CI runs, except the image build.
check: lint test e2e

# The image has no git history, so the version (git describe: last tag, commits since, sha, dirty) is passed in.
export TOC_VERSION := env("TOC_VERSION", `git describe --tags --long --dirty --always --match 'v[0-9]*' 2>/dev/null || true`)

# Every setup is a folder in environments/ with its own compose.yaml and .env.example. Validates the argument.
[private]
setup-check $setup:
    #!/usr/bin/env bash
    set -euo pipefail
    case "$setup" in
        dev) ;;
        prod)
            echo "'prod' is the server deployment (environments/prod/); it is not started from here." >&2
            exit 1
            ;;
        *)
            echo "Unknown setup '$setup'. Local setups:" >&2
            echo "  dev   the working copy as the production image, with the development bypass" >&2
            exit 1
            ;;
    esac

# A new setup has no .env (it is git-ignored and holds local settings): start from the documented example.
[private]
dotenv $setup: (setup-check setup)
    #!/usr/bin/env bash
    set -euo pipefail
    dir="environments/$setup"
    if [ ! -f "$dir/.env" ]; then
        cp "$dir/.env.example" "$dir/.env"
        echo "Created $dir/.env from .env.example. Adjust it for your setup."
    fi

# Build and start a setup in the background: dev (see environments/README.md)
up $setup: (dotenv setup)
    mkdir -p "data/$setup"
    docker compose -f "environments/$setup/compose.yaml" up --build -d

# Stop a setup; extra arguments go to `docker compose down`
down $setup *args: (setup-check setup)
    docker compose -f environments/{{ setup }}/compose.yaml down {{ args }}

# Follow the logs of a setup
logs $setup *args: (setup-check setup)
    docker compose -f environments/{{ setup }}/compose.yaml logs -f {{ args }}

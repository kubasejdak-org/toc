# TOC

## Overview

TOC is a single-user, self-hosted application replacing selected Notion workflows. It keeps content in portable
Markdown/YAML files and is meant for desktop, tablet and phone. It runs on a Linux server with Docker Compose.

Main features of the first release (planned):

- **capture**: quick Inbox capture that can later be turned into notes and tasks,
- **notes and tasks**: basic visual note editing and a task lifecycle with priorities and dates,
- **scratchpad**: one global page for unstructured content,
- **search**: full-text search with matching excerpts.

**Status:** Inbox capture, promotion, the Scratchpad, tasks and Focus are usable; the note editor and search are not
yet. See [`docs/development-plan.md`](docs/development-plan.md).

The UI is a responsive web application with a light, dark or system theme. The running version is shown in the
navigation; click it to see what changed.

## Core Principles

- Files first: Markdown/YAML files and binary assets are authoritative; SQLite is a rebuildable index.
- Content integrity: no silent overwrite or loss; conditional writes, visible save state, no lost drafts.
- Purpose-built product for one user: coded pages, no page builder or workflow engine.
- Authorization is enforced by the backend; there is no unauthenticated production shortcut.
- Simplicity and operability without AI assistance are explicit design goals.

## Architecture

### Components

- **`backend`**: FastAPI REST API under `/api`; in the image it also serves the built frontend. Currently provides
  storage for notes, tasks, captures and the scratchpad, index maintenance, the health endpoint and the authorization
  boundary.
- **`frontend`**: React single-page application. Currently the Inbox, Tasks, Focus, the Scratchpad and a backend status
  page.
- **`e2e`**: Playwright browser tests on desktop and mobile viewports.
- **`environments`**: one folder per way of running the image with Docker Compose (`dev`, `prod`); see
  [`environments/README.md`](environments/README.md).

The target design is in [`docs/architecture.md`](docs/architecture.md).

### Technologies

- **Languages**: Python 3.14 (minimum 3.13), TypeScript
- **Backend**: FastAPI, managed with uv
- **Frontend**: React, Vite, Tailwind CSS, shadcn/ui, TanStack Query, React Router; Node.js 22 and npm
- **Command runner**: just
- **Testing**: pytest, Vitest, React Testing Library, Playwright
- **Static analysis**: Ruff, mypy, oxlint, TypeScript, Prettier
- **CI**: GitHub Actions

### Repository Structure

```bash
toc/
├── .devcontainer/      # Development container definition
├── .github/workflows/  # CI: lint, tests, E2E and image builds (no publishing yet)
├── backend/            # FastAPI application, pytest tests, uv project
│   ├── src/toc/        # Application package
│   └── tests/          # Backend tests
├── environments/       # Compose setups: dev (local image), prod (server)
├── docs/               # Requirements, architecture, domain model, UX, decisions, plan
├── e2e/                # Playwright browser tests (desktop and mobile viewports)
├── frontend/           # React + TypeScript + Vite + shadcn/ui application, Vitest tests
├── AGENTS.md           # Instructions for AI agents
├── CHANGELOG.md        # User-facing changes per release
├── Dockerfile          # The single application image (frontend build + backend)
└── justfile            # Command recipes (setup, dev, up, check, ...)
```

### Documentation

- [`docs/requirements.md`](docs/requirements.md): **what** the product must do.
- [`docs/architecture.md`](docs/architecture.md): **how** it is built.
- [`docs/domain-model.md`](docs/domain-model.md): entities, storage and invariants.
- [`docs/ux.md`](docs/ux.md): UI behavior and presentation.
- [`docs/decisions.md`](docs/decisions.md): significant decisions and rationale.
- [`docs/development-plan.md`](docs/development-plan.md): milestones and open questions.
- [`CHANGELOG.md`](CHANGELOG.md): user-facing changes.
- [`AGENTS.md`](AGENTS.md): working rules for coding agents.

## Development and Deployment

Development happens in the devcontainer (VS Code: _Reopen in Container_), which requires Docker on the host;
`just setup` runs automatically. TOC is deployed as one Docker image, run with Docker Compose from a folder in
[`environments/`](environments/README.md) (start there to find the right configuration). The authoritative technology
stack and deployment model are in [`docs/architecture.md`](docs/architecture.md).

### Required tools and versions

| Purpose                | Tool                                   | Version                                                                    |
| ---------------------- | -------------------------------------- | -------------------------------------------------------------------------- |
| Run or build the image | Docker Engine, Compose v2              | Docker 29 / Compose 5 (tested; any current release with BuildKit works)    |
| Image bases            | `kubasejdak/python`, `kubasejdak/node` | `python:3.14-26.04`, `node:22-26.04` (see D-011)                           |
| Backend development    | Python, uv                             | Python 3.13+ (devcontainer and image: 3.14), uv 0.13 (`uv.lock` committed) |
| Frontend development   | Node.js, npm                           | Node.js 22+, npm 10+ (`package-lock.json` committed)                       |
| Browser tests          | Playwright                             | 1.65.1; the version in `.devcontainer/Dockerfile` must match `e2e/`        |
| Command recipes        | [just](https://just.systems)           | 1.x; `just` lists the recipes, each wraps a documented command             |

TOC has no command-line parameters: the backend starts with `uvicorn` and is configured through `TOC_*` environment
variables (see [Configuration](#configuration)).

### Quick start (Docker Compose)

Requirements: see [Required tools and versions](#required-tools-and-versions). Pick a setup in
[`environments/`](environments/README.md):

| Setup  | For                                                               |
| ------ | ----------------------------------------------------------------- |
| `dev`  | your working copy as the real image, with demo data, on localhost |
| `prod` | the server deployment (not started with `just`)                   |

```sh
just up dev      # build and start; creates environments/dev/.env on first use
just logs dev    # follow the logs
just down dev    # stop and remove the container
just             # lists all recipes
```

Open <http://localhost:8080>. The `dev` setup runs with the development authentication bypass and creates sample notes,
tasks and captures in an empty workspace (`data/dev/`); delete that directory to start again. The first start creates
`environments/<setup>/.env` from the setup's `.env.example` (git-ignored: it holds local settings); an `.env` created
before a new setting was added is not updated, so compare it with `.env.example`.

The server deployment is described in [`environments/prod/README.md`](environments/prod/README.md).

> [!NOTE]
>
> Cloudflare Access verification is not implemented yet (Milestone 4). Until then the `prod` setup denies every API
> request, so the UI shows "Backend unavailable".

## Workspace and Configuration

### Workspace

At startup the backend upgrades content in an older data format and rebuilds the index in `.index/`. Before an upgrade
it copies the Markdown and YAML files to `.snapshots/<timestamp>/`; delete old snapshots yourself. To roll back, stop
the application, copy a snapshot's files back and run the previous version.

`GET /api/maintenance/verify` lists unusable files, leftovers of interrupted saves and index differences.
`POST /api/maintenance/rebuild` rebuilds the index, for example after editing files by hand. The API is described at
`/api/docs`.

> [!NOTE]
>
> Saving a note keeps frontmatter fields you added by hand, but not YAML comments or formatting. Run only one backend
> process per workspace.

### Configuration

| Variable                    | Used by          | Purpose                                                  | Default                                               |
| --------------------------- | ---------------- | -------------------------------------------------------- | ----------------------------------------------------- |
| `TOC_ENV`                   | backend          | `development`, `test` or `production`                    | `production`                                          |
| `TOC_WORKSPACE_DIR`         | backend          | Directory of user content and the index                  | `workspace`; `/data` in the image                     |
| `TOC_DEV_AUTH_BYPASS`       | backend          | Allow requests without authentication (development only) | `false`                                               |
| `TOC_VERSION`               | backend          | Version from `git describe`; `just up` passes it         | unset: asks git, else `<package>+unknown`             |
| `TOC_CHANGELOG_PATH`        | backend          | `CHANGELOG.md` shown under the version                   | the repository file; `/app/CHANGELOG.md` in the image |
| `TOC_DEMO_DATA`             | backend          | Create sample content in an empty workspace at startup   | `false`; `true` in `environments/dev`                 |
| `TOC_FRONTEND_DIST_DIR`     | backend          | Built frontend to serve under `/`                        | unset; `/app/static` in the image                     |
| `TOC_BACKEND_URL`           | Vite             | Backend that the development server proxies `/api` to    | `http://localhost:8000`                               |
| `TOC_PORT`                  | Compose          | Host port on localhost                                   | `8080`                                                |
| `TOC_IMAGE`, `TOC_DATA_DIR` | Compose (`prod`) | Pinned image and the host directory mounted as `/data`   | required                                              |
| `CLOUDFLARE_TUNNEL_TOKEN`   | Compose (`prod`) | Token of the optional `cloudflared` service              | empty; keep it in an untracked `.env`                 |

Compose settings live in `environments/<setup>/.env` (git-ignored; `.env.example` lists them). A `prod` data directory
must exist and be writable by user ID 1000 before the stack starts.

> [!IMPORTANT]
>
> The authentication bypass is accepted only when `TOC_ENV` is `development` or `test`. The backend refuses to start
> with it in production.

### Local development (devcontainer)

```sh
just setup               # install backend, frontend and e2e dependencies (runs automatically in the devcontainer)
just dev                 # backend on :8000 and Vite on http://localhost:5173 with hot reload, authentication bypass on
just dev-backend-debug   # backend with debugpy on :5678; use the "Attach to backend (debugpy)" launch configuration
```

Vite proxies `/api` to the backend. `npm run build` in `frontend/` produces `frontend/dist`; set `TOC_FRONTEND_DIST_DIR`
to it to let the backend serve the UI itself, as the image does.

### Checks

```sh
just check          # lint, tests and browser tests, as CI runs them
just format         # apply formatting
```

| Area     | Lint                                    | Format check                   | Type check          | Tests           | Build           |
| -------- | --------------------------------------- | ------------------------------ | ------------------- | --------------- | --------------- |
| Backend  | `uv run ruff check .`                   | `uv run ruff format --check .` | `uv run mypy`       | `uv run pytest` | n/a             |
| Frontend | `npm run lint`                          | `npm run format:check`         | `npm run typecheck` | `npm test`      | `npm run build` |
| Docs     | `just lint-docs` (Prettier on Markdown) |                                |                     |                 |                 |
| Browser  |                                         |                                |                     | `just e2e`      |                 |

Run backend commands in `backend/` and frontend commands in `frontend/`. Coverage is informational, with no minimum:
`uv run pytest --cov` in `backend/`, `npm run test:coverage` in `frontend/`.

### Versions and changelog

The version in the navigation (click it for "What's new") comes from git:
`git describe --tags --long --dirty --always --match 'v[0-9]*'` is shown as `v0.3.0` on a tagged commit,
`v0.3.0-12-g1a2b3c4` after 12 further commits and with `-dirty` appended for uncommitted changes (just `1a2b3c4` without
any tag). The image has no git history, so `just up` passes the value in (`TOC_VERSION` build argument); a source
checkout asks git directly. The changelog dialog shows [`CHANGELOG.md`](CHANGELOG.md) and marks the section of the
running version.

### Releases

Add the notes to `CHANGELOG.md` (rename **Unreleased** to the version, without `v` but with the date as `YYYY-MM-DD`,
then add a new empty **Unreleased**), commit, tag it (`git tag v0.2.0`) and push the tag. Every change that users notice
gets a line under **Unreleased**. Publishing images to GHCR is part of Milestone 4.

### Continuous integration

GitHub Actions (`.github/workflows/ci.yml`) runs on pull requests and on `main`: backend lint, types and tests; frontend
lint, types, tests and build; the Markdown format check; the browser tests; and a build of the image (not published).
Run `just check` locally to get the same result before pushing.

### Code quality

- **Formatting**: Ruff for Python and Prettier for everything it supports, both with 120-character lines
- **Static analysis**: Ruff lint, strict mypy, oxlint and the TypeScript compiler
- **Tests**: backend, frontend component and browser tests

### Important notes

1. **Structure**: backend code lives in the `toc` package under `backend/src/`. Frontend code is in `frontend/src/`,
   with pages in `pages/`, API calls in `api/` and shadcn/ui components in `components/ui/`; import them via `@/`.
2. **Authorization**: add API routes to the router that depends on `require_owner`, so they are protected by default.
   Production must never get an unauthenticated shortcut.
3. **Testing**: add tests with every change. Backend tests are in `backend/tests/`, component tests sit next to their
   component as `*.test.tsx`, and browser tests are in `e2e/tests/`.
4. **Dependencies**: managed with uv and npm; commit `uv.lock` and every `package-lock.json`. The Playwright version in
   `.devcontainer/Dockerfile` must match the one in `e2e/package.json`.
5. **User data**: `workspace/`, `data/` and `.env` files are git-ignored. Never commit them.
6. **Documentation**: update the affected documents in the same change, as described in [`AGENTS.md`](AGENTS.md).

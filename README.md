# TOC

TOC is a single-user, self-hosted application replacing selected Notion workflows. It keeps content in portable
Markdown/YAML files and is meant for desktop, tablet and phone. It runs on a Linux server with Docker Compose.

Main features of the first release (planned):

- **capture**: quick Inbox capture that can later be turned into notes and tasks,
- **notes and tasks**: basic visual note editing and a task lifecycle with priorities and dates,
- **scratchpad**: one global page for unstructured content,
- **search**: full-text search with matching excerpts.

**Status:** Inbox capture, promotion, the Scratchpad, tasks and Focus are usable; the note editor and search are not
yet. See [`docs/development-plan.md`](docs/development-plan.md).

> [!IMPORTANT]
>
> Development happens in the devcontainer, which requires Docker on the host.

## Architecture

### Components

- **`backend`**: FastAPI REST API under `/api`. Currently provides storage for notes, tasks, captures and the
  scratchpad, index maintenance, the health endpoint and the authorization boundary.
- **`frontend`**: React single-page application. Currently the Inbox, Tasks, Focus, the Scratchpad and a backend status
  page.
- **`e2e`**: Playwright browser tests on desktop and mobile viewports.
- **`deploy`**: production images (backend, and nginx serving the frontend) with a Compose stack.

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
├── deploy/             # Production Dockerfiles, nginx config and compose.yaml
├── docs/               # Requirements, architecture, domain model, UX, decisions, plan
├── e2e/                # Playwright browser tests (desktop and mobile viewports)
├── frontend/           # React + TypeScript + Vite + shadcn/ui application, Vitest tests
├── AGENTS.md           # Instructions for AI agents
├── CHANGELOG.md        # User-facing changes per release
└── justfile            # Command recipes (setup, dev, check, compose-up, ...)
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

## Usage

Start the production-style stack and open <http://localhost:8080>:

```sh
just compose-up     # create data/, then build and run in the foreground
just compose-down   # stop and remove the containers
```

> [!NOTE]
>
> Cloudflare Access verification is not implemented yet (Milestone 4). Until then the production stack denies every API
> request, so the UI shows "Backend unavailable".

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

| Variable                  | Used by | Purpose                                                  | Default                               |
| ------------------------- | ------- | -------------------------------------------------------- | ------------------------------------- |
| `TOC_ENV`                 | backend | `development`, `test` or `production`                    | `production`                          |
| `TOC_WORKSPACE_DIR`       | backend | Directory of user content and the index                  | `workspace`; `/data` in the image     |
| `TOC_DEV_AUTH_BYPASS`     | backend | Allow requests without authentication (development only) | `false`                               |
| `TOC_BACKEND_URL`         | Vite    | Backend that the development server proxies `/api` to    | `http://localhost:8000`               |
| `TOC_DATA_DIR`            | Compose | Host directory mounted as `/data`                        | `data/` in the repository             |
| `CLOUDFLARE_TUNNEL_TOKEN` | Compose | Token of the optional `cloudflared` service              | empty; keep it in an untracked `.env` |

A relative `TOC_DATA_DIR` is resolved against `deploy/`, and Compose reads `.env` from the same directory. The
`cloudflared` service is a stub that starts only with `--profile tunnel`. A custom `TOC_DATA_DIR` must exist and be
writable by user ID 1000 before the stack starts.

> [!IMPORTANT]
>
> The authentication bypass is accepted only when `TOC_ENV` is `development` or `test`. The backend refuses to start
> with it in production.

## Development

Open the repository in the devcontainer (VS Code: _Reopen in Container_); `just setup` runs automatically. The
devcontainer extends the `kubasejdak/python:3.14-26.04` image.

### Commands

- **Install dependencies**: `just setup`
- **Run with hot reload**: `just dev` (backend on `:8000`, UI on <http://localhost:5173>, authentication bypass enabled)
- **Debug the backend**: `just dev-backend-debug`, then use the _Attach to backend (debugpy)_ launch configuration
- **Run tests**: `just test` (pytest and Vitest)
- **Run browser tests**: `just e2e` (starts its own backend and Vite)
- **Run linters**: `just lint`
- **Reformat code**: `just format`
- **Run everything**: `just check` (lint, tests and browser tests)
- **Build images**: `just docker-build`

### Code Quality

- **Formatting**: Ruff for Python and Prettier for everything it supports, both with 120-character lines
- **Static analysis**: Ruff lint, strict mypy, oxlint and the TypeScript compiler
- **Tests**: backend, frontend component and browser tests
- **CI**: all of the above plus production image builds on pull requests and `main`

### Important Notes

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

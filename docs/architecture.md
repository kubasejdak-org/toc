# Architecture

## 1. Purpose

This is the authoritative technical architecture. `requirements.md` defines product behavior; this document defines how
it is built. Items not yet built are marked in `development-plan.md`.

## 2. Goals

The system should be:

- simple to understand and maintain without AI;
- safe for user content: no silent loss or overwrite;
- portable: content is readable without the application;
- easy to run locally and to host on one Linux server;
- intentionally small in runtime complexity.

## 3. High-Level Architecture

A single-user modular monolith exposing REST business operations to a React PWA.

```mermaid
flowchart LR
  UI[React PWA] --> API[FastAPI REST / Auth]
  AG[External agents / future MCP] --> API
  API --> DOMAIN[Domain services and validation]
  DOMAIN --> STORE[Atomic file store]
  DOMAIN --> INDEX[SQLite relations and FTS5 index]
  STORE --> FILES[Markdown YAML binary assets]
  JOBS[Periodic checks and scheduled jobs] --> DOMAIN
  EXT[External systems] <--> DOMAIN
```

- One backend deployment; modules for capture, notes, tasks, relationships, indexing, privacy and integrations have
  bounded interfaces.
- All writes pass the same domain service, whether they come from the UI or an authorized agent.

## 4. Technology Stack

- **Frontend:** React, TypeScript, Vite, React Router, TanStack Query, Tailwind CSS, shadcn/ui.
- **Backend:** Python, FastAPI, uv.
- **Persistence:** Markdown/YAML and binary files; SQLite with FTS5 as index.
- **Deployment:** one Docker image, Docker Compose, Cloudflare Access and Tunnel.
- **Tooling:** devcontainer, just, GitHub Actions, GHCR; pytest, httpx2, Vitest, React Testing Library, Playwright.

## 4A. Code Layout

```text
backend/src/toc/
  main.py          application factory, error handlers, startup (store open, optional demo data)
  api.py           REST routes: notes, tasks, focus, inbox and captures, scratchpad, maintenance
  changelog_api.py GET /api/changelog (releases parsed from CHANGELOG.md)
  auth.py          require_owner, the single authorization dependency of every /api route
  config.py        Settings: all TOC_* variables, validated at startup
  store.py         domain operations over files and index (the only writer)
  files.py         atomic Markdown/YAML read and write, revisions
  index.py         disposable SQLite index
  migrations.py    content-format upgrades with a snapshot
  models.py        typed object registry, input and output models
  focus.py         the Focus selection for a client-supplied day
  version.py, changelog.py   version from git describe; CHANGELOG.md parser
  demo_data.py     sample content for an empty workspace
  frontend.py      serves the built frontend with a client-route fallback
backend/tests/     pytest, one file per area
frontend/src/
  pages/           one component per workflow page (Inbox, Tasks, Focus, Scratchpad, Status)
  components/      shared pieces (AppShell, ThemeMenu, ChangelogDialog, ...) and ui/ (shadcn primitives)
  api/             typed calls to the backend; one error type for network and HTTP failures
  lib/             pure helpers (dates, labels, theme, changelog)
e2e/tests/         Playwright browser tests on a desktop and a phone viewport
```

All routes live in routers included under `/api` with the `require_owner` dependency, so a new route is protected by
default. Only `store.py` touches files and the index.

## 5. Persistence and Indexing

- Files are written first and are the source of truth (D-001). File layout is in `domain-model.md`.
- Writes use temporary files with fsync and atomic rename, and account for races with scans and backups.
- A failed index update must be detectable and recoverable; file and index writes are not one transaction.
- Rebuild/verify scans the files, validates IDs and references and recreates the index. It runs at startup and on demand
  (periodic runs are not built yet); there is no continuous file watcher.
- At startup, older content files are migrated (see `domain-model.md`) and an index with a different version is rebuilt
  (D-012).
- FTS5 indexes allowed readable text and metadata; private plaintext is never indexed by accident.

## 6. API and Concurrency

- REST with OpenAPI, used by the UI and by future CLI/MCP adapters.
- Strong input validation and object-level authorization; agent identities distinguish read and write permissions.
- Updates and deletes are conditional: `If-Match` carries the revision, a hash of the file content, so outside edits are
  detected too. A stale request returns 412 with the current revision and never overwrites.
- Writes are serialised within one backend process; run only one per workspace.
- Unusable files are reported and never rewritten. Unknown frontmatter fields are preserved.
- Autosave is debounced with visible status; browser drafts survive conflict errors. The Scratchpad keeps its draft in
  browser storage until saved, retries after failures and on reconnect, and stops on a conflict until the user chooses.
- Focus is computed for a day the client sends, because only the client knows the owner's time zone.
- A failed promotion returns 500 with the capture's current revision, so the client can retry.

## 6A. Health Endpoints

- `GET /api/health` returns `{ "status": "ok", "version": ... }` and is authorized like every other route. The UI polls
  it every 30 seconds for the "System OK" badge; any failure, including 401, shows "Backend unavailable".
- `GET /api/openapi.json` is unauthenticated and is the container health check, because it proves the process serves
  requests without revealing content.

## 7. User Interface

- Responsive, online-only PWA with purpose-coded pages (D-003). Behavior is in `ux.md`.
- Rich text is stored as standard Markdown. The editor framework is chosen after round-trip tests.

## 8. Local Development

FastAPI and Vite run as processes inside the devcontainer, with hot reload and debugpy. Vite proxies `/api` to the
backend. `just up dev` runs the production image from the working copy (D-015). Commands are in `README.md`.

## 9. Deployment

- One image (`Dockerfile`): a Node stage builds the frontend, the runtime stage is the backend, which serves the built
  files under `/` (unknown extension-less paths fall back to `index.html`) and the API under `/api` (D-015).
- Each way to run the image is a folder in `environments/` (`dev`, `prod`) with its own Compose file and `.env.example`;
  `prod` can add `cloudflared` through a Compose profile.
- The static files carry no user data; every `/api` route still requires `require_owner`.
- Content lives in a volume outside the containers; backups are managed externally.
- Deployment is manual with pinned image versions; test a data-format rollback (restoring a migration snapshot) before
  production upgrades.

## 9A. Configuration

All runtime settings are environment variables with the `TOC_` prefix, parsed and validated at startup by one settings
object; invalid values fail startup. The variables are listed in `README.md`. The image sets production defaults
(`TOC_ENV`, workspace `/data`, built frontend, changelog path); a Compose setup adds only what differs.

- **Version and changelog** (D-016): `TOC_VERSION` is the output of
  `git describe --tags --long --dirty --always --match 'v[0-9]*'`, passed in because the image has no git history
  (`just up` does it). Without it the backend asks git, then falls back to the package version marked `+unknown`.
  `CHANGELOG.md` is copied into the image, parsed by the backend into releases, groups and entries, and rendered by the
  UI as text and `code` spans only, never HTML. A missing file is an empty changelog, never an error.
- **Demo data** (D-017): `TOC_DEMO_DATA=true` creates sample content through the store at startup, only when the
  workspace holds no content at all.
- **Browser preferences** are kept in the browser, not the backend: the theme (`toc.theme`; absent means follow the
  system) and the Scratchpad draft (`toc.scratchpad.draft`).

## 10. Authentication and Security

- Cloudflare Access and Tunnel protect one canonical domain (D-004). The backend validates the Access JWT signature,
  audience, issuer and expiry; the origin cannot be reached around it.
- Until that validation exists, production denies every API request. The development bypass is refused in production.
- No application-managed accounts. Private-data unlocking, encryption and agent delegation need threat modeling first.
- Web Push and integration credentials need explicit scopes and secure secret storage.

## 11. Open Technical Questions

Each needs a spike before the related feature:

1. Rich editor Markdown round-trip and slash commands, including links and favicons.
2. Schema validation, migration and atomic write/index reconciliation.
3. Conflict UI and client-side draft retention after failed autosave.
4. Protected-data encryption, index exposure and unlock/delegation lifecycle.
5. Reliable Web Push on the target iOS PWA.
6. draw.io preview without unsafe active content.

## 11A. Failure Model

The application degrades visibly and never loses content:

- index missing, outdated or unreadable -> rebuilt from the files at startup; a failed index update marks it stale and
  the next read rebuilds it;
- unusable file (invalid YAML, a newer format) -> reported by verify and in the log, never rewritten, other content
  stays usable;
- stale or concurrent write -> 412 with the current revision; nothing is overwritten;
- failed save in the browser -> the draft stays on screen and in browser storage, saving is retried;
- failed promotion -> 500 with the capture's revision; the capture stays and a retry reuses the recorded ids;
- backend unreachable -> the UI says so and keeps the user's input;
- missing changelog -> an empty "What's new" dialog.

## 12. Explicit Non-Goals

- Notion-compatible databases, formulas or a dashboard builder.
- Real-time collaboration and offline synchronization.
- Kubernetes, microservices, distributed job queues, a separate frontend container.
- Mandatory Git history of workspace data.
- A full calendar application; existing calendars remain authoritative.
- Semantic/vector search or built-in AI chat in the first version.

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
- **Deployment:** Docker Compose, Cloudflare Access and Tunnel.
- **Tooling:** devcontainer, just, GitHub Actions, GHCR; pytest, httpx2, Vitest, React Testing Library, Playwright.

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

## 7. User Interface

- Responsive, online-only PWA with purpose-coded pages (D-003). Behavior is in `ux.md`.
- Rich text is stored as standard Markdown. The editor framework is chosen after round-trip tests.

## 8. Local Development

FastAPI and Vite run as processes inside the devcontainer, with hot reload and debugpy. Vite proxies `/api` to the
backend. Commands are in `README.md`.

## 9. Deployment

- Compose runs an nginx image with the built frontend, the backend image and, optionally, `cloudflared`.
- Content lives in a volume outside the containers; backups are managed externally.
- Deployment is manual with pinned image versions; test a data-format rollback (restoring a migration snapshot) before
  production upgrades.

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

## 12. Explicit Non-Goals

- Notion-compatible databases, formulas or a dashboard builder.
- Real-time collaboration and offline synchronization.
- Kubernetes, microservices, distributed job queues.
- Mandatory Git history of workspace data.
- A full calendar application; existing calendars remain authoritative.
- Semantic/vector search or built-in AI chat in the first version.

# TOC — Development Plan

## Working Model

Development is split into independently reviewable milestones. Each milestone must:

- leave the repository in a working state and runnable locally;
- include tests appropriate to its scope;
- avoid functionality of later milestones;
- update the affected documentation;
- finish with a short implementation report and wait for human review.

The agent must not continue to the next milestone automatically.

## Milestone 0 — Project Skeleton

**Status:** done, merged 2026-12-05.

### Goal

A clean, runnable foundation without business functionality.

### Scope

Devcontainer, FastAPI and React/Vite/shadcn projects, lint/format/test recipes, CI, Compose baseline.

### Expected Result

A fresh clone opens in the devcontainer without host-installed project dependencies; backend and frontend hot-reload; a
Python breakpoint stops; a browser smoke test passes locally and in CI.

### Verification

Verified: `just check` in a container built from the devcontainer image; `docker compose` build and run with health
check, and CI on `main`. Not yet verified: breakpoint stop and hot reload in an opened devcontainer.

## Milestone 1 — File Store and API Foundations

**Status:** done, accepted 2026-12-11.

### Goal

Durable, safe storage behind an API.

### Scope

Typed model registry and validation, UUID-named Markdown with frontmatter, revision checks, atomic writes, SQLite index
and rebuild, `schema_version` with the migration runner and its snapshot (D-012), error handling, basic authorization
boundary.

### Expected Result

- A sample note can be created, read, updated and deleted through the API and inspected as a Markdown file.
- Changing its title keeps the filename; rebuilding the index returns equivalent content.
- A stale revision is rejected without data loss.
- An index or interrupted-save fault is detected and recoverable.
- A test-only migration upgrades old files after taking a snapshot; files from a newer version stay unchanged.

### Not Included

Only the Note type is registered. Relationships and their reference checks arrive with the types that need them
(Milestone 3), periodic verification and full-text search with Milestone 4.

## Milestone 2 — Capture and Scratchpad

**Status:** done, accepted 2026-12-11. Not yet covered: attachments and grouping or filtering the Inbox by category
(requirements 1.1 and 1.3 stay open); the task fields beyond status and priority arrive with Milestone 3.

### Goal

The first useful capture flow.

### Scope

Capture editor, Inbox list, quick-create of notes and tasks, promotion to one or more objects, Scratchpad autosave.

### Expected Result

- An untyped thought is captured and later turned into two objects.
- The capture does not disappear if any creation failed.
- A note or task can be created in Inbox on a phone-size screen.
- Scratchpad shows save state truthfully, including during a simulated outage.

## Milestone 3 — Basic Notes and Tasks

**Status:** in progress. Tasks, filters and Focus are implemented (2026-12-11); the editor proof of concept, note
templates and the review checkpoint are still open. Editor choice: D-014.

### Goal

Everyday note and task work.

### Scope

Editor proof of concept with Markdown round-trip, baseline note templates, task lifecycle, priority, deadline, scheduled
day and flag, list filters, initial Focus view. Only the relations this milestone needs.

### Expected Result

- Headings, lists, checklists and links survive editing, saving and reopening.
- Today and overdue states are correct; done tasks are not overdue.
- Tasks can be filtered by status and priority, including completed ones.

### Review Checkpoint

Validate editor fidelity before expanding rich-text features. Revisit layout and home page on the running UI.

## Milestone 3A — Environments and Polish

**Status:** done 2026-12-17 (verified with `just check` and a running `just up dev`; the owner's review is open).

### Goal

Make TOC easy to run, to recognize and to document, after the model of the owner's other tools.

### Scope

One image served by the backend and one folder per Docker setup (D-015), the version and "What's new" dialog (D-016),
opt-in demo data (D-017), the theme menu and semantic status tokens (D-018), loading, empty and error states with retry,
and the documentation sections that describe them.

### Not Included

A user manual in the app, toasts and announcements; lint warnings that existed before (`oxlint --deny-warnings` waits
until they are fixed).

## Milestone 4 — Search, Conflicts and Deployment

### Goal

A usable, deployed MVP.

### Scope

Full-text search with excerpts across implemented types, relationship browsing, responsive navigation and PWA, conflict
resolution UI, Cloudflare Access/Tunnel guide, token verification, release workflow, backup/restore checklist, periodic
consistency verification.

### Expected Result

- Search finds a phrase in a note and excludes inaccessible data.
- Two tabs editing one note get conflict handling; neither draft is lost.
- The PWA loads over HTTPS on supported phones.
- A pinned image version is deployed manually; a restored backup rebuilds the index.

## Later Increments (order open)

- Projects, hierarchical Areas, Topics, Notebooks and cross-type views.
- Rich attachments, Mermaid, draw.io previews, advanced templates.
- Recurring tasks, delegation and follow-ups, archive and delete workflows.
- Web Push reminders and calendar integration.
- Knowledge Hub.
- Person pages, leadership workflows, privacy and encryption.
- Full Focus-inspired previews, daily notes, planning dashboards.
- Azure DevOps, GitHub, reMarkable and homelab integrations; MCP tools for external agents.
- Task delegation to an external Software Factory with result review and manual takeover.
- Built-in AI assistant with temporary grants to private content.

## Priority If Time Runs Out

1. Cloudflare Access token verification (nothing is usable in production without it).
2. Note editor, then full-text search.
3. Conflict resolution UI.
4. Release workflow and backup/restore checklist.
5. Everything else in this document.

## Open Questions

| Question                                                  | Decide before                |
| --------------------------------------------------------- | ---------------------------- |
| Home page, layouts and mobile navigation                  | After the first working UI   |
| Image publishing (GHCR) and rollback procedure            | Milestone 4                  |
| Token verification, direct-origin, MFA and machine access | Milestone 4                  |
| Recurrence persistence and history                        | Recurring tasks              |
| Resource data model                                       | Resources                    |
| Archive defaults per type                                 | Archive workflows            |
| Encryption, key management and private indexing           | Private content              |
| Reminder rules and frequency                              | Notifications                |
| First calendars and integrations                          | Integrations                 |
| Full Focus and leadership page content                    | Planning and leadership work |

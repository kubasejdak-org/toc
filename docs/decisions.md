# TOC – Decisions

This file records significant decisions, why they were made and which alternatives were rejected. Product behavior is
specified in the requirements document.

Each entry carries the date it was added to this file (`YYYY.MM.DD`).

## D-001 — Files first with a rebuildable index

**Date:** 2026.11.10

**Decision:** Persist owned records as Markdown with YAML frontmatter and attachments as ordinary files. SQLite is only
a rebuildable index for relationships, search and views. Normal writes go through the application API; outside changes
are reconciled periodically, with manual reindexing. No Git history of user data in the MVP.

**Reason:** User data must be portable, recoverable from backups and usable by future tools without a proprietary
database. Accepted cost: file and index writes cannot be one transaction, so recovery and failure tests are required.
Not chosen: SQL database as source of truth; continuous file watching.

## D-002 — Immutable UUIDs and one owner per relationship

**Date:** 2026.11.10

**Decision:** Each record has an immutable UUID as filename and frontmatter ID. A relationship is stored once in its
owner record; the index provides reverse lookup and editing from either side. Parent hierarchies have one parent per
child.

**Reason:** Objects belong to many areas, projects and notebooks, and links must work both ways without duplicated
authority; renaming never breaks links. Accepted cost: reverse-side edits write the owner, and referential integrity and
deletion must be implemented and tested. Not chosen: paths or titles as identity; storing a link in both records.

## D-003 — Coded workflow pages instead of a page builder

**Date:** 2026.11.10

**Decision:** Pages are React code with reusable components, possibly with different desktop and mobile layouts.
Navigation follows workflows; Area pages are separate contextual views.

**Reason:** The owner wants a polished workflow-specific product, built with coding agents, not runtime page
configuration. Accepted cost: new workflow pages require code changes. Not chosen: configurable dashboard or Notion-like
builder; navigation only by record type.

## D-004 — Single user behind Cloudflare Access

**Date:** 2026.11.10

**Decision:** One canonical hostname through Cloudflare Access and Tunnel, also on the LAN. No application login; the
backend validates the Access token and the origin cannot be bypassed. Person and Team records are not accounts.

**Reason:** Personal, possibly sensitive content for one owner, reachable from several devices without router port
forwarding. Accepted cost: dependency on Cloudflare; machine access and private-content unlocking need separate designs.
Not chosen: own username/password and multi-user roles; a separate LAN sign-in route.

## D-005 — Monorepo, devcontainer, Compose and manual deployment (image layout superseded by D-015)

**Date:** 2026.11.10

**Decision:** One public GitHub monorepo, one devcontainer with Python/uv and Node/npm, GitHub Actions with images on
GHCR, Docker Compose on one Linux server, manually triggered deployment of selected versions.

**Reason:** One developer with coding agents needs easy debugging, CI and low-maintenance homelab hosting. Not chosen:
multiple repositories or devcontainers; Kubernetes; automatic production deployment.

## D-006 — Inbox captures become new typed objects

**Date:** 2026.11.10

**Decision:** Converting a raw capture creates one or more new objects with new identities; the capture is kept until
all writes succeed. Typed items can also be quick-created directly in Inbox.

**Reason:** Conversion stays explicit and schema-safe and allows several results. Accepted cost: partial failure must
not lose the source or silently duplicate targets. Not chosen: changing the type of an existing record in place.

## D-007 — Ubuntu 26.04 defaults as the toolchain baseline

**Date:** 2026.11.22

**Decision:** The devcontainer and application images build on `ubuntu:26.04` with its Python and Node.js LTS packages.
(amended by D-010: the devcontainer extends the owner's Python image; and by D-011: application images build on
`kubasejdak` images; the nginx frontend image is superseded by D-015)

**Reason:** The owner wants the distribution defaults and LTS versions. Not chosen: separately pinned Python 3.13 and
Node 22; newest available releases.

## D-008 — `just` as the command runner

**Date:** 2026.11.22

**Decision:** The `justfile` is the single command surface for setup, development, checks and the local Docker setups.

**Reason:** Owner's choice. Accepted cost: one more tool to install. Not chosen: Makefile; npm scripts driving Python.

## D-009 — Tailwind, TanStack Query and React Router from the start

**Date:** 2026.11.22

**Decision:** The frontend scaffold includes Tailwind (with shadcn/ui), TanStack Query and React Router.

**Reason:** shadcn/ui needs Tailwind; TanStack Query suits autosave and conflict state; React Router serves workflow
navigation. Not chosen: adding router and data fetching only when Milestone 2 needs them.

## D-010 — The devcontainer extends `kubasejdak/python`

**Date:** 2026.12.05

**Decision:** For now the devcontainer builds on `kubasejdak/python:3.14-26.04` and adds Node.js, npm and just from
Ubuntu packages plus the Playwright browser, following the `docker-python` repository's Dockerfile conventions. The
application images in `deploy/` are unchanged. (amended by D-011: the application images also build on the owner's
images)

**Reason:** The owner wants to use their own Python image and its conventions. Not chosen: building the devcontainer
directly on `ubuntu:26.04` (D-007).

## D-011 — Application images build on the `kubasejdak` images

**Date:** 2026.12.05

**Decision:** The backend image builds on `kubasejdak/python:3.14-26.04` and the frontend build stage on
`kubasejdak/node:22-26.04`, following the owner's Dockerfile conventions. The frontend is still served by
`nginx:stable-alpine`.

**Reason:** The owner wants the images to follow their standards. Not chosen: plain `ubuntu:26.04` with distribution
packages (D-007).

## D-012 — Automatic migration of the index and content files

**Date:** 2026.12.06

**Decision:** Both upgrade automatically at startup. An index with a different version is deleted and rebuilt from the
files. Content files carry a `schema_version`; older ones are copied to a snapshot and then migrated by ordered steps.
Files from a newer version are reported and left unchanged. No database migration tool is used.

**Reason:** With one user, a forgotten manual step is a bigger risk than an automatic one that takes a snapshot first,
and a rebuildable index (D-001) needs no migration scripts. Accepted cost: snapshots use disk space and are removed
manually. Not chosen: a manual migration command; Alembic.

## D-013 — Promotion is retried idempotently

**Date:** 2026.12.11

**Decision:** When a capture is promoted, the ids of the new objects are recorded in the capture before any of them is
written. If a save fails, the capture stays and a retry reuses the recorded ids, skips objects that already exist and
never overwrites them. The capture is removed only after all targets exist. A retry must use the same number and types
of targets. New objects land in Inbox for review.

**Reason:** Partial failure must neither lose the source nor duplicate targets (D-006). Accepted cost: edits to a target
that was saved by the failed attempt are not applied on retry; the user edits that object afterwards. Not chosen:
rolling back created objects; leaving partial results for manual cleanup.

## D-014 — Tiptap and CommonMark with GFM for note editing

**Date:** 2026.12.11

**Decision:** Notes are edited visually with Tiptap and stored as CommonMark plus GitHub Flavored Markdown (task lists,
tables, strikethrough). The editor is introduced as a proof of concept in Milestone 3, after the task features, and its
Markdown round-trip is validated before rich-text features grow.

**Reason:** Tiptap is headless and extensible enough for later Mermaid and image blocks, and its Markdown output keeps
files readable in any tool. Accepted cost: round-trip fidelity for less common constructs must be tested. Not chosen:
Milkdown (smaller ecosystem, less flexible for custom blocks); Lexical (more low-level work); CommonMark only
(checklists would need a non-standard form).

## D-015 — One image and one folder per Docker setup

**Date:** 2026.12.17

**Decision:** TOC ships as one image: the backend serves the built frontend under `/` and the API under `/api`. There is
no separate nginx image. Every way of running the image has its own folder in `environments/` with a `compose.yaml` and
a `.env.example` (`dev` for the working copy, `prod` for the server); `just up|down|logs <setup>` starts the local one.
Coding with hot reload stays in the devcontainer (`just dev`).

**Reason:** One image is one thing to build, version, pin and roll back, and the backend already has to know the
authorization boundary, so the same process serves both. Per-setup folders keep all run configuration in one place and
out of the README. Accepted cost: static files are served by Python (a single user does not need more), and a Cloudflare
proxy or tunnel is the only layer in front. Not chosen: keeping nginx for static files; one Compose file with profiles.

## D-016 — Version from `git describe`, changelog parsed by the backend

**Date:** 2026.12.17

**Decision:** The running version is the output of `git describe --tags --long --dirty --always --match 'v[0-9]*'`. The
image has no git history, so `just up` passes it in as `TOC_VERSION`; a source checkout asks git; otherwise the package
version marked `+unknown` is shown. `CHANGELOG.md` (Keep a Changelog format) is copied into the image and parsed by the
backend; the UI shows it under the version label as text and `code` spans.

**Reason:** One source of truth for "what am I running" that needs no manual bump, and a changelog the owner already
maintains for users. Accepted cost: a plain `docker build` without the build argument shows `+unknown`. Not chosen: a
version field edited by hand; rendering Markdown (and so HTML) from the changelog.

## D-017 — Demo data is opt-in and only seeds an empty workspace

**Date:** 2026.12.17

**Decision:** `TOC_DEMO_DATA=true` creates sample captures, notes, tasks and a Scratchpad text through the normal store
at startup, only when the workspace contains no content at all. It is on in `environments/dev` and off everywhere else.

**Reason:** A first look at the UI should not need typing, and the check "workspace is empty" makes it impossible to mix
sample data into real content or overwrite it. Accepted cost: emptying the workspace completely and restarting creates
the samples again. Not chosen: a marker file recording that seeding happened (more state in the workspace); fixtures
loaded by a separate command.

## D-018 — Semantic status tokens and a three-way theme menu

**Date:** 2026.12.17

**Decision:** State colors are the design tokens `status-success`, `-warning`, `-danger` and `-info` (light and dark
values), used by pills and notes; no component hard-codes a palette color. The theme is chosen in a Light/Dark/System
menu, System by default.

**Reason:** Both themes stay first-class and contrast is tuned in one place; following the system matches phone and
desktop expectations. Accepted cost: one more CSS layer to keep in step with shadcn's variables. Not chosen: a
light/dark toggle only; per-component Tailwind palette classes.

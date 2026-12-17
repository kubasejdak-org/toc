# AGENTS.md

## Start Here

Before changing code, read:

1. `docs/requirements.md`
2. `docs/architecture.md`
3. `docs/domain-model.md`
4. `docs/ux.md`
5. `docs/decisions.md`
6. `docs/development-plan.md`

Document responsibilities:

- `docs/requirements.md` defines **what** the product must do.
- `docs/architecture.md` defines the technical architecture.
- `docs/domain-model.md` defines domain concepts, storage and invariants.
- `docs/ux.md` defines UI behavior and presentation.
- `docs/decisions.md` records significant decisions and their reasons.
- `docs/development-plan.md` defines milestone scope and order, and what is still open.
- `README.md` explains how to run, check and configure the project.
- `CHANGELOG.md` tells users what changed per release.

Do not duplicate content between documents; link instead.

## Core Rules

- **Files first**: Markdown/YAML files and binary assets are authoritative. SQLite is a rebuildable index and never the
  only store of user content.
- **Identity and relationships**: Every object has an immutable UUID. A relationship is stored once, in its owning
  record, and can be navigated from either side.
- **Content integrity**: Never silently overwrite or lose content: conditional writes, visible save state, in-app
  conflict resolution, no lost drafts.
- **Purpose-built product**: Single user, self-hosted. Pages are coded for real workflows. No page builder, configurable
  workflow engine or microservices.
- **Scope**: Build only what the current milestone needs. Do not implement future modules speculatively.

## Simplicity

The project must remain understandable and operable without AI assistance.

Follow `docs/architecture.md`. Do not add dependencies, infrastructure, runtime services or broad abstractions unless a
concrete requirement justifies them.

## Requirements Discipline

When editing `docs/requirements.md`:

- describe observable behavior, not implementation;
- keep requirements testable and unambiguous;
- do not mention classes, functions, libraries, database tables, routes or filenames in functional requirements;
- preserve the grouped format and stable numbering;
- tick an item only once it is implemented and verified.

## Keeping Documentation Current

After a significant change, update the documents it affects in the same piece of work:

- `docs/requirements.md`: new, changed or removed observable behavior;
- `docs/architecture.md`, `docs/domain-model.md`, `docs/ux.md`: current technical, domain and UI behavior;
- `docs/decisions.md`: a new decision when a choice has lasting consequences or alternatives were considered; supersede
  old entries instead of rewriting them;
- `docs/development-plan.md`: milestone status, scope changes and open questions;
- `README.md`, `environments/README.md` and `environments/*/.env.example`: new commands, tools or settings;
- `CHANGELOG.md`: a user-facing line under **Unreleased** for each new feature or notable behavior change.

Keep the changelog short and written for users. Leave out internal refactors, test and documentation changes, and fixes
to features that are still unreleased. Never rename **Unreleased** or tag a version unless asked.

## Security

Authorization is enforced by the backend.

Never add an unauthenticated production shortcut, expose the application origin around Cloudflare Access, reveal private
metadata or log secrets.

Never commit credentials, `.env` secrets or workspace data.

## Testing

Add tests appropriate to the change. Prioritize:

- file store and index reconciliation;
- schema validation errors;
- concurrent and stale writes;
- Inbox promotion;
- autosave failures;
- key frontend workflows.

Run `just check` before reporting a change as done.

## UI

Follow `docs/ux.md`. Consider desktop, tablet and phone, light/dark/system themes, loading/empty/error states, keyboard
and touch use, and status cues that do not rely only on color. Prefer existing shadcn/ui primitives.

## Change Discipline

Work in small, reviewable increments.

If a request, the implementation and the requirements conflict, or a material design question is open:

1. identify the conflict;
2. do not silently reinterpret the requirement or invent product behavior;
3. propose the smallest resolution and ask;
4. update the authoritative document after the decision.

Destructive or security-sensitive actions, deployments and GitHub writes need explicit approval.

## Definition of Done

A change is complete when the behavior is implemented, relevant checks pass, authorization is enforced, error states are
handled and the affected documentation is updated.

Report what changed, what was tested (never claim unrun tests passed), what was not verified and what is still open.

## Leave It Ready to Verify

When finishing work, leave the system running and rebuilt, so the owner can check the result immediately:

- Restart or rebuild every component the change affects: dev servers, devcontainer environment, or Compose images for
  changes to `Dockerfile` or `environments/`.
- Run it where the owner works: in the running devcontainer if there is one, otherwise on the host. Stop only processes
  you started yourself.
- End the report with the URL to open and what to look at. Say so if something cannot be shown yet or a step is left to
  the owner, such as rebuilding the devcontainer.

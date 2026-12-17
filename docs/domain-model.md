# Domain Model

## 1. Principles

- Types have application-defined schemas, not user-defined properties. Optional fields may be omitted.
- Each entity is a file with a UUID filename and matching frontmatter `id`, with a Markdown body where meaningful.
- Relationships are stored once and navigated or edited from either side (D-002).
- Most relationships are many-to-many; parent hierarchies are exceptions. Paths are not identities.
- Archive is independent of lifecycle status. Private is independent of Area membership.

## 2. Entities

| Type          | Purpose                                  | Initial release | Notes                                        |
| ------------- | ---------------------------------------- | --------------- | -------------------------------------------- |
| Note          | Knowledge, journals, meetings            | Yes (basic)     | Variants are templates sharing one schema    |
| Task          | Action, planning, delegation, recurrence | Yes (basic)     | Child tasks and checklists are distinct      |
| Inbox capture | Raw uncategorized material               | Yes             | Promoted into new typed objects (D-006)      |
| Scratchpad    | One global unstructured page             | Yes             | One durable Markdown document                |
| Attachment    | Binary asset referenced by content       | As needed       | UUID file, original name kept in a manifest  |
| Project       | Goal-oriented grouping and progress      | Later           | Many-to-many with Areas and Tasks            |
| Area          | Hierarchical scope of responsibility     | Later           | May have custom-coded views                  |
| Topic         | Controlled label vocabulary              | Later           | One shared dictionary, no per-topic document |
| Notebook      | Logical collection of notes              | Later           | Many-to-many with Notes                      |
| Person        | Optional profile, family or work         | Later           | Not a login account                          |
| Team          | Grouping of people                       | Later           | Not a permission group                       |
| Resource      | Saved external item                      | Later           | Representation still open                    |

## 3. Task

- `status`: `inbox`, `to_refine`, `backlog`, `in_progress`, `done`.
- `priority`: `low`, `normal` (default), `high`, `critical`.
- `due_date`: deadline; `scheduled_date`: intended work day; `day_preference`: `any`, `weekday`, `weekend`.
- `flagged`: short-term attention, independent of priority.
- Dates are stored as plain YAML dates; files without the planning fields load with defaults.
- `follow_up_date`: when the owner should check progress.
- `assignees`: Person references or literal names, groupable by displayed name.
- `parent_task`: at most one; child tasks are ordinary tasks.
- `recurrence`: preferably one task whose status and next date reset on completion; missed instances do not accumulate
  and history is not required for the MVP.
- `archived`, `private`: independent flags.
- Checklist items in the body are not child tasks.

## 3a. Inbox and Scratchpad

- A capture has no title; its first line stands in for one. Frontmatter holds the pending promotion, if any.
- An item is in Inbox when it is a capture, a task with status `inbox`, or a note with `inbox: true`.
- The Scratchpad is `scratchpad.md` with a UUID created on first save. Without the file it reads as empty, and the first
  write must say it expects the document not to exist.

## 4. Relationships

Proposed ownership, to be confirmed when each type is implemented:

| Relationship               | Owner              | Reverse view                 |
| -------------------------- | ------------------ | ---------------------------- |
| Note → Projects            | Note               | Project lists Notes          |
| Note → Notebooks           | Note               | Notebook lists Notes         |
| Task → Projects            | Task               | Project lists Tasks          |
| Task → parent Task         | Child Task         | Parent lists children        |
| Task → assignees           | Task               | Person page or name grouping |
| Project → Areas            | Project            | Area lists Projects          |
| Area → parent Area         | Child Area         | Parent lists subareas        |
| Note/Task/Project → Topics | Referencing entity | Topic lists tagged objects   |

## 5. Storage Layout

Paths are illustrative; an object's filename never changes when its title does.

```text
workspace/
  notes/<uuid>.md
  tasks/<uuid>.md
  projects/<uuid>.md
  areas/<uuid>.md
  people/<uuid>.md
  notebooks/<uuid>.md
  resources/<uuid>.md
  inbox/<uuid>.md
  topics.yaml
  scratchpad.md
  attachments/<uuid>.<extension>
  attachments/manifest.yaml
```

Consider per-asset metadata instead of one manifest if concurrency warrants it.

Every Markdown and YAML content file records an integer `schema_version`. Migration snapshots are kept in
`workspace/.snapshots/<timestamp>/` and are never indexed.

## 6. Invariants

### Format migration

1. Nothing is changed until the snapshot of the Markdown and YAML files is complete. Attachment binaries are not copied.
2. Steps run in version order and each file is written atomically.
3. A failure stops startup and keeps the snapshot; rerunning skips files that are already current.
4. Files with a newer version are never written.

### Inbox promotion

1. The capture stays intact during conversion.
2. The user chooses target types and edits their fields.
3. New objects get new UUIDs and are validated and saved. The UUIDs are recorded in the capture first, so a retry after
   a partial failure reuses them and never overwrites an existing object (D-013).
4. The capture is removed only after all of them succeeded (or kept if the UI offers it).
5. New objects start in Inbox for review.

### Deletion and archive

- `done` is not `archived`; views can show all completed or only active items.
- No Trash initially; external backups are the recovery mechanism.
- Deleting a project unlinks by default. Deleting its exclusive tasks is optional; shared tasks and notes are never
  deleted implicitly.
- Deleting a parent task asks whether to delete or detach the children.
- Other cascades are deferred; dangling references must be prevented.

### Privacy

An object's own privacy rule takes precedence over Area defaults. Private frontmatter can reveal confidential metadata,
so a privacy design is required before encrypted documents or agent access.

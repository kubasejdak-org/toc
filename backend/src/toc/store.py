"""Domain service for stored objects. All reads and writes go through here."""

import json
import logging
import sqlite3
import threading
from collections.abc import Callable
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ValidationError

from toc import files, migrations
from toc.errors import (
    InvalidFileError,
    NotFoundError,
    PromotionIncompleteError,
    PromotionMismatchError,
    StaleRevisionError,
)
from toc.focus import build_focus
from toc.index import Index, IndexEntry
from toc.models import (
    CAPTURE,
    NOTE,
    REGISTRY,
    TASK,
    Capture,
    CaptureInput,
    CaptureMeta,
    Focus,
    InboxItem,
    Note,
    NoteInput,
    NoteMeta,
    NoteSummary,
    ObjectMeta,
    ObjectType,
    PlannedTarget,
    Priority,
    Promoted,
    PromotionInput,
    Scratchpad,
    ScratchpadInput,
    ScratchpadMeta,
    Task,
    TaskInput,
    TaskMeta,
    TaskStatus,
    TaskSummary,
)

logger = logging.getLogger(__name__)

SCRATCHPAD_FILE = "scratchpad.md"
NEW_REVISION = "new"
CAPTURE_TITLE_LENGTH = 80
TASK_INDEXED_FIELDS = ("status", "priority", "due_date", "scheduled_date", "day_preference", "flagged")


class Problem(BaseModel):
    path: str
    reason: str


class Report(BaseModel):
    problems: list[Problem]


def _title_of(meta: ObjectMeta, body: str) -> str:
    if isinstance(meta, NoteMeta | TaskMeta):
        return meta.title
    # A capture has no title of its own: its first non-empty line stands in for one.
    first = next((line.strip() for line in body.splitlines() if line.strip()), "")
    return first[:CAPTURE_TITLE_LENGTH]


def _in_inbox(meta: ObjectMeta) -> bool:
    if isinstance(meta, NoteMeta):
        return meta.inbox
    if isinstance(meta, TaskMeta):
        return meta.status == TaskStatus.INBOX
    return isinstance(meta, CaptureMeta)


def _data_of(meta: ObjectMeta) -> str:
    if isinstance(meta, TaskMeta):
        return json.dumps(meta.model_dump(mode="json", include=set(TASK_INDEXED_FIELDS)))
    return "{}"


def _entry(object_type: ObjectType, meta: ObjectMeta, body: str, revision: str) -> IndexEntry:
    # Timestamps are normalised to UTC so that the index sorts them correctly.
    return IndexEntry(
        id=str(meta.id),
        type=object_type.name,
        title=_title_of(meta, body),
        created_at=meta.created_at.astimezone(UTC).isoformat(),
        updated_at=meta.updated_at.astimezone(UTC).isoformat(),
        revision=revision,
        in_inbox=_in_inbox(meta),
        data=_data_of(meta),
    )


def _frontmatter(meta: ObjectMeta) -> dict[str, Any]:
    """YAML-safe values, with timestamps kept as native YAML timestamps."""
    native = {name: value for name, value in meta.model_dump().items() if isinstance(value, date)}
    return meta.model_dump(mode="json") | native


def _output[M: BaseModel](model: type[M], meta: ObjectMeta, body: str, revision: str) -> M:
    return model.model_validate({**meta.model_dump(), "body": body, "revision": revision})


class Store:
    """One instance per workspace and one process: the lock serialises writes within it."""

    def __init__(self, workspace: Path) -> None:
        self.workspace = workspace
        self.index = Index(workspace)
        self._lock = threading.RLock()
        self._index_stale = False

    def open(self) -> None:
        """Prepare the workspace at startup: migrate older files, then rebuild the index."""
        files.ensure_directory(self.workspace.resolve())
        migrations.migrate(self.workspace)
        for problem in self.rebuild().problems:
            logger.warning("%s: %s", problem.path, problem.reason)

    def is_empty(self) -> bool:
        """True when the workspace holds no content at all (used to decide whether demo data may be created)."""
        with self._lock:
            return not self._scan()[0] and not self._scratchpad_path().exists()

    # Files

    def _path(self, object_type: ObjectType, object_id: UUID) -> Path:
        return self.workspace / object_type.directory / f"{object_id}.md"

    def _parse_meta(
        self, validate: Callable[[dict[str, Any]], ObjectMeta], path: Path, data: bytes
    ) -> tuple[ObjectMeta, str]:
        raw, body = files.parse_markdown(data)
        version = raw.get("schema_version")
        if type(version) is int and version > migrations.CURRENT_SCHEMA_VERSION:
            raise InvalidFileError("written by a newer version of the application")
        if type(version) is int and 1 <= version < migrations.CURRENT_SCHEMA_VERSION:
            raise InvalidFileError("older data format; restart the application to migrate it")
        try:
            meta = validate(raw)
        except ValidationError as error:
            raise InvalidFileError(files.describe_validation_error(error)) from None
        return meta, body

    def _parse(self, object_type: ObjectType, path: Path, data: bytes) -> tuple[ObjectMeta, str]:
        meta, body = self._parse_meta(object_type.validate, path, data)
        if path.name != f"{meta.id}.md":
            raise InvalidFileError("id does not match the filename")
        return meta, body

    def _read(self, object_type: ObjectType, object_id: UUID) -> tuple[ObjectMeta, str, str]:
        path = self._path(object_type, object_id)
        try:
            data = path.read_bytes()
        except FileNotFoundError:
            raise NotFoundError(f"No such {object_type.name}") from None
        meta, body = self._parse(object_type, path, data)
        return meta, body, files.revision_of(data)

    def _write(self, object_type: ObjectType, meta: ObjectMeta, body: str) -> str:
        """Save the file, then update the index. Returns the new revision."""
        data = files.render_markdown(_frontmatter(meta), body)
        files.atomic_write(self._path(object_type, meta.id), data)
        revision = files.revision_of(data)
        # The file is already saved, so an index failure must not turn this into a failed request.
        try:
            self.index.upsert(_entry(object_type, meta, body, revision))
        except sqlite3.Error:
            self._mark_index_stale()
        return revision

    def _mark_index_stale(self) -> None:
        logger.exception("Index update failed; it will be rebuilt before it is next used")
        self._index_stale = True

    def _create(
        self, object_type: ObjectType, fields: dict[str, Any], body: str, object_id: UUID | None = None
    ) -> tuple[ObjectMeta, str, str]:
        now = datetime.now(UTC)
        meta = object_type.validate(
            {
                "id": object_id or uuid4(),
                "schema_version": migrations.CURRENT_SCHEMA_VERSION,
                "created_at": now,
                "updated_at": now,
                **fields,
            }
        )
        with self._lock:
            return meta, body, self._write(object_type, meta, body)

    def _update(
        self, object_type: ObjectType, object_id: UUID, revision: str, fields: dict[str, Any], body: str
    ) -> tuple[ObjectMeta, str, str]:
        with self._lock:
            meta, _, current = self._read(object_type, object_id)
            if current != revision:
                raise StaleRevisionError(current)
            updated = meta.model_copy(update={**fields, "updated_at": datetime.now(UTC)})
            return updated, body, self._write(object_type, updated, body)

    def _delete(self, object_type: ObjectType, object_id: UUID, revision: str) -> None:
        with self._lock:
            _, _, current = self._read(object_type, object_id)
            if current != revision:
                raise StaleRevisionError(current)
            self._remove(object_type, object_id)

    def _remove(self, object_type: ObjectType, object_id: UUID) -> None:
        files.delete_file(self._path(object_type, object_id))
        try:
            self.index.remove(object_type.name, str(object_id))
        except sqlite3.Error:
            self._mark_index_stale()

    # Notes

    def create_note(self, content: NoteInput) -> Note:
        return _output(Note, *self._create(NOTE, content.model_dump(exclude={"body"}), content.body))

    def get_note(self, object_id: UUID) -> Note:
        return _output(Note, *self._read(NOTE, object_id))

    def list_notes(self) -> list[NoteSummary]:
        return [NoteSummary.model_validate(entry, from_attributes=True) for entry in self._entries(NOTE.name)]

    def update_note(self, object_id: UUID, content: NoteInput, revision: str) -> Note:
        updated = self._update(NOTE, object_id, revision, content.model_dump(exclude={"body"}), content.body)
        return _output(Note, *updated)

    def delete_note(self, object_id: UUID, revision: str) -> None:
        self._delete(NOTE, object_id, revision)

    # Tasks

    def create_task(self, content: TaskInput) -> Task:
        return _output(Task, *self._create(TASK, content.model_dump(exclude={"body"}), content.body))

    def get_task(self, object_id: UUID) -> Task:
        return _output(Task, *self._read(TASK, object_id))

    def list_tasks(
        self,
        statuses: set[TaskStatus] | None = None,
        priorities: set[Priority] | None = None,
        *,
        include_done: bool = False,
    ) -> list[TaskSummary]:
        """Open tasks by default; completed ones only when asked for, by status or with ``include_done``."""
        tasks = [
            TaskSummary.model_validate({**entry.__dict__, **json.loads(entry.data)})
            for entry in self._entries(TASK.name)
        ]
        if statuses:
            tasks = [task for task in tasks if task.status in statuses]
        elif not include_done:
            tasks = [task for task in tasks if task.status != TaskStatus.DONE]
        if priorities:
            tasks = [task for task in tasks if task.priority in priorities]
        return tasks

    def focus(self, today: date) -> Focus:
        return build_focus(self.list_tasks(), today)

    def update_task(self, object_id: UUID, content: TaskInput, revision: str) -> Task:
        updated = self._update(TASK, object_id, revision, content.model_dump(exclude={"body"}), content.body)
        return _output(Task, *updated)

    def delete_task(self, object_id: UUID, revision: str) -> None:
        self._delete(TASK, object_id, revision)

    # Inbox

    def _entries(self, type_name: str | None = None, *, inbox_only: bool = False) -> list[IndexEntry]:
        with self._lock:
            if self._index_stale:
                self.rebuild()
            return self.index.entries(type_name, inbox_only=inbox_only)

    def list_inbox(self) -> list[InboxItem]:
        return [InboxItem.model_validate(entry, from_attributes=True) for entry in self._entries(inbox_only=True)]

    def create_capture(self, content: CaptureInput) -> Capture:
        return _output(Capture, *self._create(CAPTURE, {}, content.body))

    def get_capture(self, object_id: UUID) -> Capture:
        return _output(Capture, *self._read(CAPTURE, object_id))

    def update_capture(self, object_id: UUID, content: CaptureInput, revision: str) -> Capture:
        return _output(Capture, *self._update(CAPTURE, object_id, revision, {}, content.body))

    def delete_capture(self, object_id: UUID, revision: str) -> None:
        self._delete(CAPTURE, object_id, revision)

    def promote(self, object_id: UUID, content: PromotionInput, revision: str) -> list[Promoted]:
        """Turn a capture into new objects. Safe to retry: the ids are fixed by the first attempt and never overwritten.

        The capture is removed only after every target has been saved.
        """
        with self._lock:
            meta, body, current = self._read(CAPTURE, object_id)
            assert isinstance(meta, CaptureMeta)
            if current != revision:
                raise StaleRevisionError(current)
            if meta.promotion is None:
                plan = [PlannedTarget(id=uuid4(), type=target.type) for target in content.targets]
                # Recording the plan first means a retry reuses the same ids instead of creating duplicates.
                current = self._write(CAPTURE, meta.model_copy(update={"promotion": plan}), body)
            else:
                plan = meta.promotion
                if [item.type for item in plan] != [target.type for target in content.targets]:
                    raise PromotionMismatchError(
                        "A promotion of this capture is unfinished; retry it with the same number and types of items"
                    )
            try:
                for planned, target in zip(plan, content.targets, strict=True):
                    if self._path(NOTE if planned.type == "note" else TASK, planned.id).exists():
                        continue  # Saved by an earlier attempt; never overwrite it.
                    fields = (
                        {"title": target.title, "inbox": True} if planned.type == "note" else {"title": target.title}
                    )
                    self._create(NOTE if planned.type == "note" else TASK, fields, target.body, planned.id)
                self._remove(CAPTURE, object_id)
            except OSError:
                logger.exception("Promotion of a capture did not complete")
                raise PromotionIncompleteError(self._current_revision(CAPTURE, object_id, current)) from None
        return [Promoted(id=item.id, type=item.type) for item in plan]

    def _current_revision(self, object_type: ObjectType, object_id: UUID, fallback: str) -> str:
        try:
            return files.revision_of(self._path(object_type, object_id).read_bytes())
        except OSError:
            return fallback

    # Scratchpad

    def _scratchpad_path(self) -> Path:
        return self.workspace / SCRATCHPAD_FILE

    def _read_scratchpad(self) -> tuple[ScratchpadMeta, str, str] | None:
        path = self._scratchpad_path()
        try:
            data = path.read_bytes()
        except FileNotFoundError:
            return None
        meta, body = self._parse_meta(ScratchpadMeta.model_validate, path, data)
        assert isinstance(meta, ScratchpadMeta)
        return meta, body, files.revision_of(data)

    def get_scratchpad(self) -> Scratchpad:
        with self._lock:
            current = self._read_scratchpad()
        if current is None:
            return Scratchpad(body="", updated_at=None, revision=NEW_REVISION)
        meta, body, revision = current
        return Scratchpad(body=body, updated_at=meta.updated_at, revision=revision)

    def save_scratchpad(self, content: ScratchpadInput, revision: str) -> Scratchpad:
        """``NEW_REVISION`` creates the document; any other revision must match the stored one."""
        with self._lock:
            current = self._read_scratchpad()
            now = datetime.now(UTC)
            if current is None:
                if revision != NEW_REVISION:
                    raise StaleRevisionError(NEW_REVISION)
                meta = ScratchpadMeta(
                    id=uuid4(), schema_version=migrations.CURRENT_SCHEMA_VERSION, created_at=now, updated_at=now
                )
            else:
                if current[2] != revision:
                    raise StaleRevisionError(current[2])
                meta = current[0].model_copy(update={"updated_at": now})
            data = files.render_markdown(_frontmatter(meta), content.body)
            files.atomic_write(self._scratchpad_path(), data)
        return Scratchpad(body=content.body, updated_at=now, revision=files.revision_of(data))

    # Maintenance

    def _scan(self) -> tuple[list[IndexEntry], list[Problem]]:
        entries: list[IndexEntry] = []
        problems: list[Problem] = []

        def report(path: Path, reason: str) -> None:
            problems.append(Problem(path=str(path.relative_to(self.workspace)), reason=reason))

        directories = {self.workspace / object_type.directory: object_type for object_type in REGISTRY}
        for path in files.content_files(self.workspace):
            object_type = directories.get(path.parent)
            if object_type is None or path.suffix != ".md":
                continue
            try:
                data = path.read_bytes()
                meta, body = self._parse(object_type, path, data)
            except InvalidFileError as error:
                report(path, str(error))
            except OSError as error:
                report(path, f"cannot be read ({type(error).__name__})")
            else:
                entries.append(_entry(object_type, meta, body, files.revision_of(data)))
        for path in files.temporary_files(self.workspace):
            report(path, "left over from an interrupted save; check its content, then delete it")
        return entries, problems

    def verify(self) -> Report:
        """Compare files with the index without changing either."""
        with self._lock:
            entries, problems = self._scan()
            try:
                indexed = {(entry.type, entry.id): entry for entry in self.index.entries()}
            except sqlite3.Error:
                problems.append(Problem(path=str(self.index.path.relative_to(self.workspace)), reason="unreadable"))
                return Report(problems=problems)
        directories = {object_type.name: object_type.directory for object_type in REGISTRY}
        actual = {(entry.type, entry.id): entry for entry in entries}
        for key in sorted(actual.keys() | indexed.keys()):
            if actual.get(key) != indexed.get(key):
                path = f"{directories.get(key[0], key[0])}/{key[1]}.md"
                problems.append(Problem(path=path, reason="index is out of date; rebuild it"))
        return Report(problems=problems)

    def rebuild(self) -> Report:
        with self._lock:
            entries, problems = self._scan()
            self.index.replace_all(entries)
            self._index_stale = False
        return Report(problems=problems)

"""Domain service for stored objects. All reads and writes go through here."""

import logging
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from pydantic import BaseModel, ValidationError

from toc import files, migrations
from toc.errors import InvalidFileError, NotFoundError, StaleRevisionError
from toc.index import Index, IndexEntry
from toc.models import NOTE, REGISTRY, Note, NoteInput, NoteMeta, NoteSummary, ObjectType

logger = logging.getLogger(__name__)


class Problem(BaseModel):
    path: str
    reason: str


class Report(BaseModel):
    problems: list[Problem]


def _entry(object_type: ObjectType, meta: NoteMeta, revision: str) -> IndexEntry:
    # Timestamps are normalised to UTC so that the index sorts them correctly.
    return IndexEntry(
        id=str(meta.id),
        type=object_type.name,
        title=meta.title,
        created_at=meta.created_at.astimezone(UTC).isoformat(),
        updated_at=meta.updated_at.astimezone(UTC).isoformat(),
        revision=revision,
    )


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

    # Files

    def _path(self, object_type: ObjectType, object_id: UUID) -> Path:
        return self.workspace / object_type.directory / f"{object_id}.md"

    def _parse(self, object_type: ObjectType, path: Path, data: bytes) -> tuple[NoteMeta, str]:
        raw, body = files.parse_markdown(data)
        version = raw.get("schema_version")
        if type(version) is int and version > migrations.CURRENT_SCHEMA_VERSION:
            raise InvalidFileError("written by a newer version of the application")
        if type(version) is int and 1 <= version < migrations.CURRENT_SCHEMA_VERSION:
            raise InvalidFileError("older data format; restart the application to migrate it")
        try:
            meta = object_type.validate(raw)
        except ValidationError as error:
            raise InvalidFileError(files.describe_validation_error(error)) from None
        if path.name != f"{meta.id}.md":
            raise InvalidFileError("id does not match the filename")
        assert isinstance(meta, NoteMeta)  # The only registered type so far.
        return meta, body

    def _read(self, object_id: UUID) -> tuple[NoteMeta, str, str]:
        path = self._path(NOTE, object_id)
        try:
            data = path.read_bytes()
        except FileNotFoundError:
            raise NotFoundError("No such note") from None
        meta, body = self._parse(NOTE, path, data)
        return meta, body, files.revision_of(data)

    def _write(self, meta: NoteMeta, body: str) -> Note:
        data = files.render_markdown(meta.model_dump(mode="python") | {"id": str(meta.id)}, body)
        files.atomic_write(self._path(NOTE, meta.id), data)
        revision = files.revision_of(data)
        # The file is already saved, so an index failure must not turn this into a failed request.
        try:
            self.index.upsert(_entry(NOTE, meta, revision))
        except sqlite3.Error:
            self._mark_index_stale()
        return self._note(meta, body, revision)

    def _mark_index_stale(self) -> None:
        logger.exception("Index update failed; it will be rebuilt before it is next used")
        self._index_stale = True

    @staticmethod
    def _note(meta: NoteMeta, body: str, revision: str) -> Note:
        return Note(
            id=meta.id,
            title=meta.title,
            body=body,
            created_at=meta.created_at,
            updated_at=meta.updated_at,
            revision=revision,
        )

    # Notes

    def create_note(self, content: NoteInput) -> Note:
        now = datetime.now(UTC)
        meta = NoteMeta(
            id=uuid4(),
            schema_version=migrations.CURRENT_SCHEMA_VERSION,
            created_at=now,
            updated_at=now,
            title=content.title,
        )
        with self._lock:
            return self._write(meta, content.body)

    def get_note(self, object_id: UUID) -> Note:
        return self._note(*self._read(object_id))

    def list_notes(self) -> list[NoteSummary]:
        with self._lock:
            if self._index_stale:
                self.rebuild()
            entries = self.index.entries(NOTE.name)
        return [NoteSummary.model_validate(entry, from_attributes=True) for entry in entries]

    def update_note(self, object_id: UUID, content: NoteInput, revision: str) -> Note:
        with self._lock:
            meta, _, current = self._read(object_id)
            if current != revision:
                raise StaleRevisionError(current)
            updated = meta.model_copy(update={"title": content.title, "updated_at": datetime.now(UTC)})
            return self._write(updated, content.body)

    def delete_note(self, object_id: UUID, revision: str) -> None:
        with self._lock:
            _, _, current = self._read(object_id)
            if current != revision:
                raise StaleRevisionError(current)
            files.delete_file(self._path(NOTE, object_id))
            try:
                self.index.remove(NOTE.name, str(object_id))
            except sqlite3.Error:
                self._mark_index_stale()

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
                meta, _ = self._parse(object_type, path, data)
            except InvalidFileError as error:
                report(path, str(error))
            except OSError as error:
                report(path, f"cannot be read ({type(error).__name__})")
            else:
                entries.append(_entry(object_type, meta, files.revision_of(data)))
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

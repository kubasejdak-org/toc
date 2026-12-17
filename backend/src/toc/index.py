"""SQLite index of the content files. Disposable: it can always be rebuilt from the files (D-001)."""

import sqlite3
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import astuple, dataclass
from pathlib import Path

INDEX_VERSION = 3
INDEX_PATH = Path(".index") / "toc.db"


@dataclass(frozen=True)
class IndexEntry:
    id: str
    type: str
    title: str
    created_at: str
    updated_at: str
    revision: str
    in_inbox: bool
    data: str = "{}"  # JSON with the type-specific fields that views filter on


class Index:
    def __init__(self, workspace: Path) -> None:
        self.path = workspace / INDEX_PATH

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _is_current(self) -> bool:
        if not self.path.exists():
            return False
        try:
            with self._connect() as connection:
                version: int = connection.execute("PRAGMA user_version").fetchone()[0]
        except sqlite3.DatabaseError:
            return False
        return version == INDEX_VERSION

    def replace_all(self, entries: Iterable[IndexEntry]) -> None:
        """Recreate the content, discarding a database of another version or a damaged one."""
        self.path.parent.mkdir(exist_ok=True)
        if not self._is_current():
            self.path.unlink(missing_ok=True)
        with self._connect() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS objects (id TEXT, type TEXT, title TEXT, created_at TEXT, "
                "updated_at TEXT, revision TEXT, in_inbox INTEGER, data TEXT, PRIMARY KEY (type, id))"
            )
            connection.execute(f"PRAGMA user_version = {INDEX_VERSION}")
            connection.execute("DELETE FROM objects")
            connection.executemany("INSERT INTO objects VALUES (?, ?, ?, ?, ?, ?, ?, ?)", map(astuple, entries))

    def upsert(self, entry: IndexEntry) -> None:
        with self._connect() as connection:
            connection.execute("INSERT OR REPLACE INTO objects VALUES (?, ?, ?, ?, ?, ?, ?, ?)", astuple(entry))

    def remove(self, type_name: str, object_id: str) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM objects WHERE type = ? AND id = ?", (type_name, object_id))

    def entries(self, type_name: str | None = None, *, inbox_only: bool = False) -> list[IndexEntry]:
        query = "SELECT id, type, title, created_at, updated_at, revision, in_inbox, data FROM objects"
        conditions: list[str] = []
        parameters: tuple[str, ...] = ()
        if type_name:
            conditions.append("type = ?")
            parameters = (type_name,)
        if inbox_only:
            conditions.append("in_inbox = 1")
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        with self._connect() as connection:
            rows = connection.execute(f"{query} ORDER BY updated_at DESC, id", parameters).fetchall()
        return [IndexEntry(row[0], row[1], row[2], row[3], row[4], row[5], bool(row[6]), row[7]) for row in rows]

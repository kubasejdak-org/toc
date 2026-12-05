from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from toc import files, migrations


def add_label(_: Path, meta: dict[str, Any], body: str) -> tuple[dict[str, Any], str]:
    """A made-up version 1 to 2 step."""
    return meta | {"label": "added"}, body


def write_note(workspace: Path, version: int = 1) -> Path:
    note_id = uuid4()
    path = workspace / "notes" / f"{note_id}.md"
    meta = {
        "id": str(note_id),
        "schema_version": version,
        "created_at": "2026-01-01T00:00:00Z",
        "updated_at": "2026-01-01T00:00:00Z",
        "title": "Old",
    }
    files.atomic_write(path, files.render_markdown(meta, "body\n"))
    return path


def contents(workspace: Path) -> dict[Path, bytes]:
    return {path.relative_to(workspace): path.read_bytes() for path in files.content_files(workspace)}


def test_snapshot_then_upgrade(tmp_path: Path) -> None:
    old, newer = write_note(tmp_path), write_note(tmp_path, version=3)
    (tmp_path / "topics.yaml").write_text("schema_version: 1\ntopics: []\n")
    (tmp_path / "notes" / "broken.md").write_text("no frontmatter")
    before = contents(tmp_path)

    result = migrations.migrate(tmp_path, target=2, migrations={1: add_label})

    assert result.migrated == 2
    assert result.snapshot is not None
    assert contents(result.snapshot) == before
    meta, body = files.parse_markdown(old.read_bytes())
    assert (meta["schema_version"], meta["label"], body) == (2, "added", "body\n")
    assert "schema_version: 2" in (tmp_path / "topics.yaml").read_text()
    assert newer.read_bytes() == before[newer.relative_to(tmp_path)]
    assert (tmp_path / "notes" / "broken.md").read_text() == "no frontmatter"
    assert migrations.migrate(tmp_path, target=2, migrations={1: add_label}).snapshot is None


def test_nothing_to_do_takes_no_snapshot(tmp_path: Path) -> None:
    write_note(tmp_path)
    assert migrations.migrate(tmp_path) == migrations.MigrationResult()
    assert not (tmp_path / migrations.SNAPSHOT_DIRECTORY).exists()


def test_failure_keeps_snapshot_and_rerun_finishes(tmp_path: Path) -> None:
    paths = sorted([write_note(tmp_path), write_note(tmp_path)])
    before = contents(tmp_path)

    def fail_second(relative: Path, meta: dict[str, Any], body: str) -> tuple[dict[str, Any], str]:
        if relative.name == paths[1].name:
            raise RuntimeError("private text")
        return add_label(relative, meta, body)

    with pytest.raises(migrations.MigrationError) as error:
        migrations.migrate(tmp_path, target=2, migrations={1: fail_second})

    assert "private text" not in str(error.value)
    assert paths[1].read_bytes() == before[paths[1].relative_to(tmp_path)]
    (snapshot,) = (tmp_path / migrations.SNAPSHOT_DIRECTORY).iterdir()
    assert contents(snapshot) == before
    assert migrations.migrate(tmp_path, target=2, migrations={1: add_label}).migrated == 1


def test_invalid_result_is_not_written(tmp_path: Path) -> None:
    path = write_note(tmp_path)
    before = path.read_bytes()

    def drop_title(_: Path, meta: dict[str, Any], body: str) -> tuple[dict[str, Any], str]:
        return {key: value for key, value in meta.items() if key != "title"}, body

    with pytest.raises(migrations.MigrationError, match="title"):
        migrations.migrate(tmp_path, target=2, migrations={1: drop_title})
    assert path.read_bytes() == before


def test_failed_snapshot_changes_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    write_note(tmp_path)
    before = contents(tmp_path)

    def fail(*_: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(files, "atomic_write", fail)
    with pytest.raises(OSError):
        migrations.migrate(tmp_path, target=2, migrations={1: add_label})
    assert contents(tmp_path) == before


def test_missing_step_changes_nothing(tmp_path: Path) -> None:
    write_note(tmp_path)
    before = contents(tmp_path)
    with pytest.raises(migrations.MigrationError, match="no migration"):
        migrations.migrate(tmp_path, target=2, migrations={})
    assert contents(tmp_path) == before
    assert not (tmp_path / migrations.SNAPSHOT_DIRECTORY).exists()

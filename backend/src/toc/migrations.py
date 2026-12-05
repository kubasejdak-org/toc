"""Automatic migration of content files to the current data format (D-012)."""

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from toc import files
from toc.errors import InvalidFileError, StoreError
from toc.models import REGISTRY

logger = logging.getLogger(__name__)

CURRENT_SCHEMA_VERSION = 1
SNAPSHOT_DIRECTORY = ".snapshots"

# A step receives the workspace-relative path, the metadata and the Markdown body (empty for YAML files) and returns
# the new metadata and body. ``schema_version`` is set by the runner.
Step = Callable[[Path, dict[str, Any], str], tuple[dict[str, Any], str]]

# Keyed by the version a step upgrades from.
MIGRATIONS: dict[int, Step] = {}


class MigrationError(StoreError):
    pass


@dataclass(frozen=True)
class MigrationResult:
    migrated: int = 0
    snapshot: Path | None = None


def _read(path: Path) -> tuple[dict[str, Any], str]:
    data = path.read_bytes()
    if path.suffix == ".md":
        return files.parse_markdown(data)
    return files.load_yaml_mapping(files.decode(data)), ""


def _render(path: Path, meta: dict[str, Any], body: str) -> bytes:
    if path.suffix == ".md":
        return files.render_markdown(meta, body)
    return files.dump_yaml(meta).encode()


def _version_of(path: Path) -> int | None:
    """``None`` for files without a readable version; verification reports those, migration never touches them."""
    try:
        meta, _ = _read(path)
    except InvalidFileError:
        return None
    version = meta.get("schema_version")
    return version if type(version) is int and version >= 1 else None


def _snapshot(workspace: Path) -> Path:
    """Copy all content files. The directory gets its final name only once the copy is complete."""
    final = workspace / SNAPSHOT_DIRECTORY / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    partial = final.with_name(f"{final.name}.partial")
    for source in files.content_files(workspace):
        files.atomic_write(partial / source.relative_to(workspace), source.read_bytes())
    partial.rename(final)
    return final


def _upgrade(workspace: Path, path: Path, version: int, target: int, migrations: Mapping[int, Step]) -> bytes:
    relative = path.relative_to(workspace)
    try:
        meta, body = _read(path)
        for current in range(version, target):
            meta, body = migrations[current](relative, meta, body)
            meta["schema_version"] = current + 1
        for object_type in REGISTRY:
            if relative.parent == Path(object_type.directory) and path.suffix == ".md":
                object_type.validate(meta)
        return _render(path, meta, body)
    except ValidationError as error:
        raise MigrationError(f"{relative}: {files.describe_validation_error(error)}") from None
    except Exception as error:
        # Only the exception type: its message may quote user content.
        raise MigrationError(f"{relative}: migration step failed ({type(error).__name__})") from None


def migrate(
    workspace: Path, *, target: int = CURRENT_SCHEMA_VERSION, migrations: Mapping[int, Step] = MIGRATIONS
) -> MigrationResult:
    """Upgrade older files after taking a snapshot. Raising leaves the snapshot in place; rerunning is safe."""
    outdated: list[tuple[Path, int]] = []
    for path in files.content_files(workspace):
        version = _version_of(path)
        if version is not None and version < target:
            outdated.append((path, version))
    if not outdated:
        return MigrationResult()

    missing = sorted({step for _, version in outdated for step in range(version, target) if step not in migrations})
    if missing:
        raise MigrationError(f"no migration from schema version {missing[0]}")

    snapshot = _snapshot(workspace)
    logger.info("Snapshot taken before migration: %s", snapshot)
    for path, version in outdated:
        files.atomic_write(path, _upgrade(workspace, path, version, target, migrations))
    logger.info("Migrated %d file(s) to schema version %d", len(outdated), target)
    return MigrationResult(migrated=len(outdated), snapshot=snapshot)

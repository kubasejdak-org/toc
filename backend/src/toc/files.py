"""Reading and atomically writing Markdown files with YAML frontmatter."""

import hashlib
import os
import re
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from toc.errors import InvalidFileError

_FRONTMATTER = re.compile(r"\A---\r?\n(.*?)^---(?:\r?\n|\Z)", re.DOTALL | re.MULTILINE)


def revision_of(data: bytes) -> str:
    """Content hash, so that changes made outside the application are detected too."""
    return hashlib.sha256(data).hexdigest()


def decode(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise InvalidFileError("not valid UTF-8") from None


def load_yaml_mapping(text: str) -> dict[str, Any]:
    try:
        value = yaml.safe_load(text)
    except (yaml.YAMLError, ValueError) as error:
        mark = getattr(error, "problem_mark", None)
        where = f" at line {mark.line + 1}" if mark else ""
        # The parser message quotes the file, so it is deliberately not included.
        raise InvalidFileError(f"invalid YAML{where}") from None
    if not isinstance(value, dict):
        raise InvalidFileError("YAML content is not a mapping")
    return value


def dump_yaml(value: dict[str, Any]) -> str:
    return yaml.safe_dump(value, sort_keys=False, allow_unicode=True)


def parse_markdown(data: bytes) -> tuple[dict[str, Any], str]:
    text = decode(data)
    match = _FRONTMATTER.match(text)
    if not match:
        raise InvalidFileError("missing frontmatter")
    return load_yaml_mapping(match.group(1)), text[match.end() :]


def render_markdown(meta: dict[str, Any], body: str) -> bytes:
    return f"---\n{dump_yaml(meta)}---\n{body}".encode()


def describe_validation_error(error: ValidationError) -> str:
    """Field names and rules only; pydantic's default text would repeat the file's values."""
    return "; ".join(f"{'.'.join(map(str, item['loc']))}: {item['msg']}" for item in error.errors())


def _fsync_directory(directory: Path) -> None:
    descriptor = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def ensure_directory(directory: Path) -> None:
    if not directory.is_dir():
        ensure_directory(directory.parent)
        directory.mkdir(exist_ok=True)
        _fsync_directory(directory.parent)


def atomic_write(path: Path, data: bytes) -> None:
    """Replace ``path`` so that readers see either the old or the new content, never a partial file."""
    ensure_directory(path.parent)
    mode = path.stat().st_mode & 0o777 if path.exists() else 0o644
    descriptor, name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    _fsync_directory(path.parent)


def delete_file(path: Path) -> None:
    path.unlink()
    _fsync_directory(path.parent)


def _walk(root: Path) -> Iterator[Path]:
    for directory, subdirectories, names in os.walk(root):
        subdirectories[:] = sorted(name for name in subdirectories if not name.startswith("."))
        for name in sorted(names):
            path = Path(directory) / name
            if not path.is_symlink():
                yield path


def content_files(root: Path) -> list[Path]:
    """Markdown and YAML content, skipping hidden files and directories (index, snapshots, temporary files)."""
    return [path for path in _walk(root) if path.suffix in {".md", ".yaml"} and not path.name.startswith(".")]


def temporary_files(root: Path) -> list[Path]:
    """Leftovers of interrupted saves."""
    return [path for path in _walk(root) if path.name.startswith(".") and path.suffix == ".tmp"]

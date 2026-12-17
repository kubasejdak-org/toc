"""The running version, taken from ``git describe`` (``vX.Y.Z-<commits since tag>-g<sha>[-dirty]``).

The container image has no git history: ``just up`` runs ``git describe`` on the host and passes the result as
``TOC_VERSION`` (build argument). Running from a source checkout asks git directly (D-016).
"""

import re
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from toc.config import Settings

DESCRIBE_COMMAND = ["git", "describe", "--tags", "--long", "--dirty", "--always", "--match", "v[0-9]*"]

#: ``git describe`` abbreviates to 7 characters by default; a full sha is shortened to match.
SHORT_SHA_LENGTH = 7

_WITH_TAG = re.compile(r"^(?P<tag>.+)-(?P<commits>\d+)-g(?P<sha>[0-9a-f]{4,40})(?P<dirty>-dirty)?$")
_WITHOUT_TAG = re.compile(r"^(?P<sha>[0-9a-f]{4,40})(?P<dirty>-dirty)?$")


@dataclass(frozen=True)
class VersionInfo:
    #: Human-readable: ``0.3.0``, ``0.3.0+12 (1a2b3c4)``, ``0.3.0+12 (1a2b3c4)-dirty``, ``1a2b3c4`` (no tag yet).
    display: str
    #: The release this build was made from (``0.3.0``), or ``None`` for builds after the last tag or without tags.
    release: str | None
    #: The most recent tag without the leading ``v``, if any.
    base: str | None
    commits_since_tag: int | None
    sha: str | None
    dirty: bool


def package_version() -> str:
    try:
        return version("toc")
    except PackageNotFoundError:  # pragma: no cover - only when running from an uninstalled source tree
        return "0.0.0"


def parse_describe(raw: str) -> VersionInfo | None:
    """Interpret the output of ``git describe --tags --long --dirty --always``."""
    text = raw.strip()
    if match := _WITH_TAG.match(text):
        base = match["tag"].removeprefix("v")
        commits, sha, dirty = int(match["commits"]), match["sha"][:SHORT_SHA_LENGTH], bool(match["dirty"])
        suffix = "-dirty" if dirty else ""
        if commits == 0:
            return VersionInfo(f"{base}{suffix}", None if dirty else base, base, 0, sha, dirty)
        return VersionInfo(f"{base}+{commits} ({sha}){suffix}", None, base, commits, sha, dirty)
    if match := _WITHOUT_TAG.match(text):
        sha, dirty = match["sha"][:SHORT_SHA_LENGTH], bool(match["dirty"])
        return VersionInfo(f"{sha}-dirty" if dirty else sha, None, None, None, sha, dirty)
    return None


def _git_describe() -> str | None:
    try:
        result = subprocess.run(
            DESCRIBE_COMMAND, cwd=Path(__file__).parent, capture_output=True, text=True, timeout=3, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else None


@lru_cache
def _resolve(configured: str | None) -> VersionInfo:
    raw = configured or _git_describe()
    if raw and (info := parse_describe(raw)):
        return info
    return VersionInfo(f"{package_version()}+unknown", None, None, None, None, False)


def resolve_version(settings: Settings) -> VersionInfo:
    """``TOC_VERSION`` (build argument), else git, else the package version marked as an unknown build.

    Resolved once per process: the version of a running portal does not change.
    """
    return _resolve(settings.version)

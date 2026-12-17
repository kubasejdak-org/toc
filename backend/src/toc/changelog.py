"""Read ``CHANGELOG.md`` (Keep a Changelog format) into structure the UI can show.

Releases are ``## [1.2.3] - 2026-10-06`` (or ``## [Unreleased]``), groups are ``### Added`` etc., entries are ``- ``
bullets (continuation lines are joined). Anything else, such as the introduction and link definitions, is ignored.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

_RELEASE = re.compile(r"^##\s+\[?(?P<name>[^\]\s]+)\]?(?:\s+-\s+(?P<date>\d{4}-\d{2}-\d{2}))?\s*$")
_GROUP = re.compile(r"^###\s+(?P<title>.+?)\s*$")
_ITEM = re.compile(r"^[-*]\s+(?P<text>.+)$")


@dataclass
class ChangeGroup:
    title: str
    items: list[str] = field(default_factory=list)


@dataclass
class Release:
    #: ``1.2.3`` or ``Unreleased``.
    version: str
    date: str | None
    groups: list[ChangeGroup] = field(default_factory=list)

    @property
    def unreleased(self) -> bool:
        return self.version.lower() == "unreleased"


def parse_changelog(text: str) -> list[Release]:
    releases: list[Release] = []
    release: Release | None = None
    group: ChangeGroup | None = None
    for line in text.splitlines():
        if match := _RELEASE.match(line):
            release = Release(match["name"].removeprefix("v"), match["date"])
            releases.append(release)
            group = None
        elif release is None:
            continue
        elif match := _GROUP.match(line):
            group = ChangeGroup(match["title"])
            release.groups.append(group)
        elif match := _ITEM.match(line):
            if group is None:
                group = ChangeGroup("Changes")
                release.groups.append(group)
            group.items.append(match["text"].strip())
        elif line.startswith((" ", "\t")) and line.strip() and group and group.items:
            group.items[-1] += " " + line.strip()
    return [item for item in releases if any(group.items for group in item.groups)]


def load_changelog(path: Path) -> list[Release]:
    """The releases of ``path``; a missing or unreadable file means no changelog (never an error)."""
    try:
        return parse_changelog(path.read_text(encoding="utf-8"))
    except OSError:
        return []

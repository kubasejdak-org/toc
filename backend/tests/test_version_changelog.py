from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from toc.changelog import load_changelog, parse_changelog
from toc.config import AppEnv, Settings
from toc.main import create_app
from toc.version import VersionInfo, parse_describe, resolve_version

CHANGELOG = """# Changelog

Intro text that is ignored.

## [Unreleased]

### Added

- Version in the sidebar.
- A long entry that
  continues on the next line.

### Fixed

- Something.

## [0.2.0] - 2026-10-06

### Changed

- Sign-in with company accounts.

## [0.1.0] - 2026-09-30

- Initial release without a group.

## [0.0.1] - 2026-09-01

Nothing listed.

[Unreleased]: https://example.invalid/compare
"""


@pytest.mark.parametrize(
    ("raw", "display", "release"),
    [
        ("v0.3.0-0-g1a2b3c4", "0.3.0", "0.3.0"),
        ("v0.3.0-0-g1a2b3c4-dirty", "0.3.0-dirty", None),
        ("v0.3.0-12-g1a2b3c4", "0.3.0+12 (1a2b3c4)", None),
        ("v0.3.0-12-g1a2b3c4-dirty\n", "0.3.0+12 (1a2b3c4)-dirty", None),
        ("0.3.0-rc.1-4-gabcdef0", "0.3.0-rc.1+4 (abcdef0)", None),
        ("1a2b3c4", "1a2b3c4", None),
        ("1a2b3c4-dirty", "1a2b3c4-dirty", None),
        # Pipeline builds: a release tag with the full commit sha, any other commit as the bare full sha.
        ("1.2.3-0-g" + "1a2b3c4d" * 5, "1.2.3", "1.2.3"),
        ("1a2b3c4d" * 5, "1a2b3c4", None),
    ],
)
def test_git_describe_is_made_readable(raw: str, display: str, release: str | None) -> None:
    info = parse_describe(raw)

    assert info is not None
    assert (info.display, info.release) == (display, release)


def test_describe_details() -> None:
    assert parse_describe("v1.2.3-12-g1a2b3c4-dirty") == VersionInfo(
        "1.2.3+12 (1a2b3c4)-dirty", None, "1.2.3", 12, "1a2b3c4", True
    )
    assert parse_describe("not a version") is None


def test_configured_version_wins() -> None:
    assert resolve_version(Settings(version="v9.8.7-3-gabcdef0")).display == "9.8.7+3 (abcdef0)"


def test_unparsable_configured_version_is_marked_unknown() -> None:
    info = resolve_version(Settings(version="???"))

    assert info.display.endswith("+unknown")
    assert info.release is None


def test_changelog_is_parsed_into_releases() -> None:
    releases = parse_changelog(CHANGELOG)

    assert [(release.version, release.date, release.unreleased) for release in releases] == [
        ("Unreleased", None, True),
        ("0.2.0", "2026-10-06", False),
        ("0.1.0", "2026-09-30", False),
    ]
    added, fixed = releases[0].groups
    assert (added.title, added.items) == (
        "Added",
        ["Version in the sidebar.", "A long entry that continues on the next line."],
    )
    assert (fixed.title, fixed.items) == ("Fixed", ["Something."])
    assert releases[2].groups[0].title == "Changes"


def test_missing_changelog_is_empty(tmp_path: Path) -> None:
    assert load_changelog(tmp_path / "missing.md") == []


def test_repository_changelog_has_an_unreleased_section() -> None:
    releases = load_changelog(Settings().changelog_path)

    assert releases and releases[0].unreleased


def test_changelog_endpoint(tmp_path: Path) -> None:
    path = tmp_path / "CHANGELOG.md"
    path.write_text(CHANGELOG)
    settings = Settings(
        env=AppEnv.TEST,
        dev_auth_bypass=True,
        workspace_dir=tmp_path / "ws",
        changelog_path=path,
        version="v0.2.0-0-g1a2b3c4",
    )

    with TestClient(create_app(settings)) as client:
        body = client.get("/api/changelog").json()
        health = client.get("/api/health").json()

    assert (body["current"], body["current_release"]) == ("0.2.0", "0.2.0")
    assert [release["version"] for release in body["releases"]] == ["Unreleased", "0.2.0", "0.1.0"]
    assert body["releases"][0]["unreleased"] is True
    assert health["version"] == "0.2.0"


def test_changelog_requires_authorization(tmp_path: Path) -> None:
    settings = Settings(env=AppEnv.TEST, dev_auth_bypass=False, workspace_dir=tmp_path / "ws")

    with TestClient(create_app(settings)) as client:
        assert client.get("/api/changelog").status_code == 401

"""REST route for the changelog shown under the version label."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from toc.auth import get_settings
from toc.changelog import load_changelog
from toc.config import Settings
from toc.version import resolve_version

router = APIRouter(prefix="/changelog")


class ChangeGroupOut(BaseModel):
    title: str
    items: list[str]


class ReleaseOut(BaseModel):
    version: str
    date: str | None
    unreleased: bool
    groups: list[ChangeGroupOut]


class ChangelogOut(BaseModel):
    #: The running version as shown in the UI.
    current: str
    #: The release the running build was made from; ``None`` for builds after the last tag ("Unreleased" applies).
    current_release: str | None
    releases: list[ReleaseOut]


@router.get("")
def changelog(settings: Annotated[Settings, Depends(get_settings)]) -> ChangelogOut:
    info = resolve_version(settings)
    return ChangelogOut(
        current=info.display,
        current_release=info.release,
        releases=[
            ReleaseOut(
                version=release.version,
                date=release.date,
                unreleased=release.unreleased,
                groups=[
                    ChangeGroupOut(title=group.title, items=group.items) for group in release.groups if group.items
                ],
            )
            for release in load_changelog(settings.changelog_path)
        ],
    )

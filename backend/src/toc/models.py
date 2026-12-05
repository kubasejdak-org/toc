"""Typed object models and the registry describing where each type is stored."""

from dataclasses import dataclass
from typing import Annotated, Any
from uuid import UUID

from pydantic import AfterValidator, AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


def _encodable(value: str) -> str:
    """JSON can carry lone surrogates, which cannot be written to a UTF-8 file."""
    try:
        value.encode()
    except UnicodeEncodeError:
        raise ValueError("text is not valid Unicode") from None
    return value


class ObjectMeta(BaseModel):
    """Frontmatter shared by every object. Unknown fields are allowed and preserved on save."""

    model_config = ConfigDict(extra="allow")

    id: UUID
    schema_version: Annotated[int, Field(strict=True, ge=1)]
    created_at: AwareDatetime
    updated_at: AwareDatetime


class NoteMeta(ObjectMeta):
    title: Title


class NoteInput(BaseModel):
    """What a client may set. Everything else is managed by the application."""

    model_config = ConfigDict(extra="forbid")

    title: Title
    body: Annotated[str, AfterValidator(_encodable)] = ""


class Note(BaseModel):
    id: UUID
    title: str
    body: str
    created_at: AwareDatetime
    updated_at: AwareDatetime
    revision: str


class NoteSummary(BaseModel):
    id: UUID
    title: str
    created_at: AwareDatetime
    updated_at: AwareDatetime
    revision: str


@dataclass(frozen=True)
class ObjectType:
    name: str
    directory: str
    meta_model: type[ObjectMeta]

    def validate(self, meta: dict[str, Any]) -> ObjectMeta:
        return self.meta_model.model_validate(meta)


NOTE = ObjectType(name="note", directory="notes", meta_model=NoteMeta)

REGISTRY: tuple[ObjectType, ...] = (NOTE,)

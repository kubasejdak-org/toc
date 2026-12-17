"""Typed object models and the registry describing where each type is stored."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Annotated, Any, Literal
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


class TaskStatus(StrEnum):
    INBOX = "inbox"
    TO_REFINE = "to_refine"
    BACKLOG = "backlog"
    IN_PROGRESS = "in_progress"
    DONE = "done"


class Priority(StrEnum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


class DayPreference(StrEnum):
    ANY = "any"
    WEEKDAY = "weekday"
    WEEKEND = "weekend"


Text = Annotated[str, AfterValidator(_encodable)]
TargetType = Literal["note", "task"]


class PlannedTarget(BaseModel):
    """An object a capture is being promoted into. Its id is fixed on the first attempt so that a retry is safe."""

    id: UUID
    type: TargetType


class NoteMeta(ObjectMeta):
    title: Title
    inbox: bool = False


class TaskMeta(ObjectMeta):
    title: Title
    status: TaskStatus = TaskStatus.INBOX
    priority: Priority = Priority.NORMAL
    due_date: date | None = None
    scheduled_date: date | None = None
    day_preference: DayPreference = DayPreference.ANY
    flagged: bool = False


class CaptureMeta(ObjectMeta):
    promotion: list[PlannedTarget] | None = None


class ScratchpadMeta(ObjectMeta):
    pass


class NoteInput(BaseModel):
    """What a client may set. Everything else is managed by the application."""

    model_config = ConfigDict(extra="forbid")

    title: Title
    body: Text = ""
    inbox: bool = False


class TaskInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Title
    body: Text = ""
    status: TaskStatus = TaskStatus.INBOX
    priority: Priority = Priority.NORMAL
    due_date: date | None = None
    scheduled_date: date | None = None
    day_preference: DayPreference = DayPreference.ANY
    flagged: bool = False


class CaptureInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1), AfterValidator(_encodable)]


class ScratchpadInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    body: Text


class PromotionTarget(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: TargetType
    title: Title
    body: Text = ""


class PromotionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    targets: Annotated[list[PromotionTarget], Field(min_length=1, max_length=20)]


class Stamped(BaseModel):
    id: UUID
    created_at: AwareDatetime
    updated_at: AwareDatetime
    revision: str


class Note(Stamped):
    title: str
    body: str
    inbox: bool


class NoteSummary(Stamped):
    title: str


class TaskSummary(Stamped):
    title: str
    status: TaskStatus
    priority: Priority
    due_date: date | None
    scheduled_date: date | None
    day_preference: DayPreference
    flagged: bool


class Task(TaskSummary):
    body: str


class Focus(BaseModel):
    """Tasks needing attention on one day. A task can appear in several lists."""

    overdue: list[TaskSummary]
    due_today: list[TaskSummary]
    scheduled_today: list[TaskSummary]
    flagged: list[TaskSummary]


class Capture(Stamped):
    body: str


class Scratchpad(BaseModel):
    body: str
    updated_at: AwareDatetime | None
    revision: str


class InboxItem(Stamped):
    type: str
    title: str


class Promoted(BaseModel):
    id: UUID
    type: TargetType


@dataclass(frozen=True)
class ObjectType:
    name: str
    directory: str
    meta_model: type[ObjectMeta]

    def validate(self, meta: dict[str, Any]) -> ObjectMeta:
        return self.meta_model.model_validate(meta)


NOTE = ObjectType(name="note", directory="notes", meta_model=NoteMeta)
TASK = ObjectType(name="task", directory="tasks", meta_model=TaskMeta)
CAPTURE = ObjectType(name="capture", directory="inbox", meta_model=CaptureMeta)

REGISTRY: tuple[ObjectType, ...] = (NOTE, TASK, CAPTURE)

"""REST routes for notes, tasks, the inbox, the scratchpad and workspace maintenance."""

from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status

from toc.models import (
    Capture,
    CaptureInput,
    Focus,
    InboxItem,
    Note,
    NoteInput,
    NoteSummary,
    Priority,
    Promoted,
    PromotionInput,
    Scratchpad,
    ScratchpadInput,
    Stamped,
    Task,
    TaskInput,
    TaskStatus,
    TaskSummary,
)
from toc.store import Report, Store

router = APIRouter()


def get_store(request: Request) -> Store:
    store: Store = request.app.state.store
    return store


def require_revision(if_match: Annotated[str | None, Header()] = None) -> str:
    """Writes to existing objects are conditional, so a stale client can never overwrite silently."""
    if if_match is None:
        raise HTTPException(status.HTTP_428_PRECONDITION_REQUIRED, "If-Match header with the revision is required")
    return if_match.strip().strip('"')


StoreDependency = Annotated[Store, Depends(get_store)]
Revision = Annotated[str, Depends(require_revision)]


def _with_etag[S: Stamped | Scratchpad](response: Response, item: S) -> S:
    response.headers["ETag"] = f'"{item.revision}"'
    return item


@router.get("/notes")
def list_notes(store: StoreDependency) -> list[NoteSummary]:
    return store.list_notes()


@router.post("/notes", status_code=status.HTTP_201_CREATED)
def create_note(content: NoteInput, store: StoreDependency, response: Response) -> Note:
    note = store.create_note(content)
    response.headers["Location"] = f"/api/notes/{note.id}"
    return _with_etag(response, note)


@router.get("/notes/{note_id}")
def get_note(note_id: UUID, store: StoreDependency, response: Response) -> Note:
    return _with_etag(response, store.get_note(note_id))


@router.put("/notes/{note_id}")
def update_note(
    note_id: UUID, content: NoteInput, revision: Revision, store: StoreDependency, response: Response
) -> Note:
    return _with_etag(response, store.update_note(note_id, content, revision))


@router.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: UUID, revision: Revision, store: StoreDependency) -> None:
    store.delete_note(note_id, revision)


@router.get("/tasks")
def list_tasks(
    store: StoreDependency,
    status_filter: Annotated[list[TaskStatus] | None, Query(alias="status")] = None,
    priority: Annotated[list[Priority] | None, Query()] = None,
    include_done: bool = False,
) -> list[TaskSummary]:
    return store.list_tasks(set(status_filter or []), set(priority or []), include_done=include_done)


@router.get("/focus")
def focus(today: date, store: StoreDependency) -> Focus:
    """``today`` comes from the client, which knows the owner's time zone."""
    return store.focus(today)


@router.post("/tasks", status_code=status.HTTP_201_CREATED)
def create_task(content: TaskInput, store: StoreDependency, response: Response) -> Task:
    task = store.create_task(content)
    response.headers["Location"] = f"/api/tasks/{task.id}"
    return _with_etag(response, task)


@router.get("/tasks/{task_id}")
def get_task(task_id: UUID, store: StoreDependency, response: Response) -> Task:
    return _with_etag(response, store.get_task(task_id))


@router.put("/tasks/{task_id}")
def update_task(
    task_id: UUID, content: TaskInput, revision: Revision, store: StoreDependency, response: Response
) -> Task:
    return _with_etag(response, store.update_task(task_id, content, revision))


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: UUID, revision: Revision, store: StoreDependency) -> None:
    store.delete_task(task_id, revision)


@router.get("/inbox")
def list_inbox(store: StoreDependency) -> list[InboxItem]:
    return store.list_inbox()


@router.post("/captures", status_code=status.HTTP_201_CREATED)
def create_capture(content: CaptureInput, store: StoreDependency, response: Response) -> Capture:
    capture = store.create_capture(content)
    response.headers["Location"] = f"/api/captures/{capture.id}"
    return _with_etag(response, capture)


@router.get("/captures/{capture_id}")
def get_capture(capture_id: UUID, store: StoreDependency, response: Response) -> Capture:
    return _with_etag(response, store.get_capture(capture_id))


@router.put("/captures/{capture_id}")
def update_capture(
    capture_id: UUID, content: CaptureInput, revision: Revision, store: StoreDependency, response: Response
) -> Capture:
    return _with_etag(response, store.update_capture(capture_id, content, revision))


@router.delete("/captures/{capture_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_capture(capture_id: UUID, revision: Revision, store: StoreDependency) -> None:
    store.delete_capture(capture_id, revision)


@router.post("/captures/{capture_id}/promote")
def promote_capture(
    capture_id: UUID, content: PromotionInput, revision: Revision, store: StoreDependency
) -> list[Promoted]:
    return store.promote(capture_id, content, revision)


@router.get("/scratchpad")
def get_scratchpad(store: StoreDependency, response: Response) -> Scratchpad:
    return _with_etag(response, store.get_scratchpad())


@router.put("/scratchpad")
def save_scratchpad(
    content: ScratchpadInput, revision: Revision, store: StoreDependency, response: Response
) -> Scratchpad:
    return _with_etag(response, store.save_scratchpad(content, revision))


@router.get("/maintenance/verify")
def verify(store: StoreDependency) -> Report:
    return store.verify()


@router.post("/maintenance/rebuild")
def rebuild(store: StoreDependency) -> Report:
    return store.rebuild()

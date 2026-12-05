"""REST routes for notes and workspace maintenance."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status

from toc.models import Note, NoteInput, NoteSummary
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


def _with_etag(response: Response, note: Note) -> Note:
    response.headers["ETag"] = f'"{note.revision}"'
    return note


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


@router.get("/maintenance/verify")
def verify(store: StoreDependency) -> Report:
    return store.verify()


@router.post("/maintenance/rebuild")
def rebuild(store: StoreDependency) -> Report:
    return store.rebuild()

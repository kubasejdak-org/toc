from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from toc import files


def if_match(item: dict[str, Any]) -> dict[str, str]:
    return {"If-Match": f'"{item["revision"]}"'}


def capture(client: TestClient, body: str = "Call the plumber\nand buy tiles") -> dict[str, Any]:
    response = client.post("/api/captures", json={"body": body})
    assert response.status_code == 201
    result: dict[str, Any] = response.json()
    return result


def inbox(client: TestClient) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = client.get("/api/inbox").json()
    return result


def promote(client: TestClient, item: dict[str, Any], types: tuple[str, ...] = ("note", "task")) -> Any:
    targets = [{"type": kind, "title": f"{kind} {index}", "body": "x"} for index, kind in enumerate(types)]
    return client.post(f"/api/captures/{item['id']}/promote", json={"targets": targets}, headers=if_match(item))


def test_capture_is_listed_with_first_line_as_title(client: TestClient, workspace: Path) -> None:
    item = capture(client)
    assert (workspace / "inbox" / f"{item['id']}.md").exists()
    [entry] = inbox(client)
    assert (entry["id"], entry["type"], entry["title"]) == (item["id"], "capture", "Call the plumber")


def test_blank_capture_is_rejected(client: TestClient) -> None:
    assert client.post("/api/captures", json={"body": "  \n "}).status_code == 422
    assert inbox(client) == []


def test_capture_can_be_edited_and_removed(client: TestClient) -> None:
    item = capture(client)
    updated = client.put(f"/api/captures/{item['id']}", json={"body": "New text"}, headers=if_match(item)).json()
    assert inbox(client)[0]["title"] == "New text"
    assert client.delete(f"/api/captures/{item['id']}", headers=if_match(updated)).status_code == 204
    assert inbox(client) == []


def test_typed_items_created_in_inbox_appear_there(client: TestClient) -> None:
    client.post("/api/notes", json={"title": "In inbox", "inbox": True})
    client.post("/api/notes", json={"title": "Filed"})
    client.post("/api/tasks", json={"title": "A task"})
    client.post("/api/tasks", json={"title": "Planned", "status": "backlog"})
    assert sorted((entry["type"], entry["title"]) for entry in inbox(client)) == [
        ("note", "In inbox"),
        ("task", "A task"),
    ]


def test_leaving_the_inbox_removes_the_item_from_it(client: TestClient) -> None:
    task = client.post("/api/tasks", json={"title": "A task"}).json()
    assert task["status"] == "inbox"
    client.put(f"/api/tasks/{task['id']}", json={"title": "A task", "status": "backlog"}, headers=if_match(task))
    assert inbox(client) == []


def test_task_validation(client: TestClient) -> None:
    assert client.post("/api/tasks", json={"title": "x", "status": "bogus"}).status_code == 422
    assert client.post("/api/tasks", json={"title": "x", "priority": "urgent"}).status_code == 422


def test_promotion_creates_independent_objects_and_removes_the_capture(client: TestClient, workspace: Path) -> None:
    item = capture(client)
    response = promote(client, item)
    assert response.status_code == 200
    created = response.json()
    assert len(created) == 2
    assert not (workspace / "inbox" / f"{item['id']}.md").exists()
    assert (workspace / "notes" / f"{created[0]['id']}.md").exists()
    assert (workspace / "tasks" / f"{created[1]['id']}.md").exists()
    assert {entry["id"] for entry in inbox(client)} == {created[0]["id"], created[1]["id"]}


def test_promotion_with_a_stale_revision_changes_nothing(client: TestClient, workspace: Path) -> None:
    item = capture(client)
    client.put(f"/api/captures/{item['id']}", json={"body": "edited elsewhere"}, headers=if_match(item))
    assert promote(client, item).status_code == 412
    assert list((workspace / "notes").glob("*.md")) == []


def test_failed_promotion_keeps_the_capture_and_a_retry_creates_no_duplicates(
    client: TestClient, workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    item = capture(client)
    real_write = files.atomic_write
    calls = 0

    def failing_write(path: Path, data: bytes) -> None:
        nonlocal calls
        if path.parent.name == "tasks":
            calls += 1
            raise OSError("disk full")
        real_write(path, data)

    monkeypatch.setattr(files, "atomic_write", failing_write)
    failed = promote(client, item)
    assert failed.status_code == 500
    assert calls == 1
    assert (workspace / "inbox" / f"{item['id']}.md").exists()
    assert len(list((workspace / "notes").glob("*.md"))) == 1
    assert list((workspace / "tasks").glob("*.md")) == []

    monkeypatch.setattr(files, "atomic_write", real_write)
    retry = client.post(
        f"/api/captures/{item['id']}/promote",
        json={"targets": [{"type": "note", "title": "n"}, {"type": "task", "title": "t"}]},
        headers={"If-Match": f'"{failed.json()["current_revision"]}"'},
    )
    assert retry.status_code == 200
    assert len(list((workspace / "notes").glob("*.md"))) == 1  # The note saved by the first attempt is reused.
    assert len(list((workspace / "tasks").glob("*.md"))) == 1
    assert not (workspace / "inbox" / f"{item['id']}.md").exists()


def test_retry_with_different_targets_is_refused(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    item = capture(client)
    real_write = files.atomic_write

    def failing_write(path: Path, data: bytes) -> None:
        if path.parent.name == "tasks":
            raise OSError("disk full")
        real_write(path, data)

    monkeypatch.setattr(files, "atomic_write", failing_write)
    failed = promote(client, item)
    monkeypatch.setattr(files, "atomic_write", real_write)
    other = {"If-Match": f'"{failed.json()["current_revision"]}"'}
    response = client.post(
        f"/api/captures/{item['id']}/promote", json={"targets": [{"type": "note", "title": "only"}]}, headers=other
    )
    assert response.status_code == 409


def test_promotion_needs_at_least_one_target(client: TestClient) -> None:
    item = capture(client)
    response = client.post(f"/api/captures/{item['id']}/promote", json={"targets": []}, headers=if_match(item))
    assert response.status_code == 422


def test_scratchpad_starts_empty_and_is_created_on_first_save(client: TestClient, workspace: Path) -> None:
    empty = client.get("/api/scratchpad").json()
    assert (empty["body"], empty["revision"]) == ("", "new")
    saved = client.put("/api/scratchpad", json={"body": "# Ideas"}, headers=if_match(empty))
    assert saved.status_code == 200
    meta, body = files.parse_markdown((workspace / "scratchpad.md").read_bytes())
    assert body == "# Ideas"
    assert "id" in meta
    assert client.get("/api/scratchpad").json()["body"] == "# Ideas"


def test_scratchpad_stale_writes_are_rejected(client: TestClient) -> None:
    empty = client.get("/api/scratchpad").json()
    first = client.put("/api/scratchpad", json={"body": "one"}, headers=if_match(empty)).json()
    assert client.put("/api/scratchpad", json={"body": "two"}, headers=if_match(empty)).status_code == 412
    second = client.put("/api/scratchpad", json={"body": "two"}, headers=if_match(first))
    assert second.status_code == 200
    stale = client.put("/api/scratchpad", json={"body": "three"}, headers=if_match(first))
    assert stale.status_code == 412
    assert stale.json()["current_revision"] == second.json()["revision"]
    assert client.get("/api/scratchpad").json()["body"] == "two"


def test_new_types_survive_an_index_rebuild(client: TestClient) -> None:
    item = capture(client)
    client.post("/api/notes", json={"title": "n", "inbox": True})
    client.post("/api/tasks", json={"title": "t"})
    before = inbox(client)
    assert client.post("/api/maintenance/rebuild").json() == {"problems": []}
    assert inbox(client) == before
    assert item["id"] in {entry["id"] for entry in before}
    assert client.get("/api/maintenance/verify").json() == {"problems": []}

import os
import sqlite3
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from toc import files
from toc.config import AppEnv, Settings
from toc.index import INDEX_PATH
from toc.main import create_app


def create(client: TestClient, title: str = "Sample", body: str = "# Heading\n\ntext\n") -> dict[str, Any]:
    response = client.post("/api/notes", json={"title": title, "body": body})
    assert response.status_code == 201
    result: dict[str, Any] = response.json()
    return result


def if_match(note: dict[str, Any]) -> dict[str, str]:
    return {"If-Match": f'"{note["revision"]}"'}


def note_path(workspace: Path, note: dict[str, Any]) -> Path:
    return workspace / "notes" / f"{note['id']}.md"


def problems(client: TestClient) -> dict[str, str]:
    return {item["path"]: item["reason"] for item in client.get("/api/maintenance/verify").json()["problems"]}


def test_create_read_update_delete(client: TestClient, workspace: Path) -> None:
    note = create(client)
    path = note_path(workspace, note)
    meta, body = files.parse_markdown(path.read_bytes())
    assert (meta["id"], meta["title"], meta["schema_version"]) == (note["id"], "Sample", 1)
    assert body == "# Heading\n\ntext\n"

    read = client.get(f"/api/notes/{note['id']}")
    assert read.json() == note
    assert read.headers["ETag"] == f'"{note["revision"]}"'

    updated = client.put(
        f"/api/notes/{note['id']}", json={"title": "Renamed ąę", "body": "new"}, headers=if_match(note)
    ).json()
    assert path.exists()  # The title changed, the filename did not.
    assert "Renamed ąę" in path.read_text()
    assert updated["created_at"] == note["created_at"]
    assert updated["revision"] != note["revision"]
    assert [item["title"] for item in client.get("/api/notes").json()] == ["Renamed ąę"]

    assert client.delete(f"/api/notes/{note['id']}", headers=if_match(updated)).status_code == 204
    assert not path.exists()
    assert client.get(f"/api/notes/{note['id']}").status_code == 404
    assert client.get("/api/notes").json() == []


@pytest.mark.parametrize("method", ["put", "delete"])
def test_stale_and_missing_revisions_change_nothing(client: TestClient, workspace: Path, method: str) -> None:
    note = create(client)
    path = note_path(workspace, note)
    path.write_bytes(path.read_bytes() + b"edited outside the application\n")
    before = path.read_bytes()
    payload: dict[str, Any] = {"json": {"title": "x", "body": ""}} if method == "put" else {}
    url = f"/api/notes/{note['id']}"

    stale = client.request(method, url, headers=if_match(note), **payload)
    assert stale.status_code == 412
    assert stale.json()["current_revision"] == files.revision_of(before)
    assert client.request(method, url, **payload).status_code == 428
    assert path.read_bytes() == before


def test_unknown_frontmatter_is_preserved(client: TestClient, workspace: Path) -> None:
    note = create(client)
    path = note_path(workspace, note)
    path.write_text(path.read_text().replace("title:", "mood: calm\nreviewed: 2026-01-02\ntitle:"))
    current = client.get(f"/api/notes/{note['id']}").json()

    client.put(f"/api/notes/{note['id']}", json={"title": "x", "body": ""}, headers=if_match(current))

    meta, _ = files.parse_markdown(path.read_bytes())
    assert (meta["mood"], str(meta["reviewed"])) == ("calm", "2026-01-02")


@pytest.mark.parametrize("body", ["", "no newline", "---\nnot frontmatter\n---\n", "windows\r\nlines\r\n"])
def test_body_round_trips_exactly(client: TestClient, body: str) -> None:
    note = create(client, body=body)
    assert client.get(f"/api/notes/{note['id']}").json()["body"] == body


@pytest.mark.parametrize(
    "payload", [{"title": "  "}, {"body": "x"}, {"title": "t", "id": str(uuid4())}, {"title": "t" * 501}]
)
def test_rejects_invalid_input(client: TestClient, payload: dict[str, str]) -> None:
    assert client.post("/api/notes", json=payload).status_code == 422


@pytest.mark.parametrize(
    ("replace", "with_", "reason"),
    [
        ("title:", "title: [secret", "invalid YAML"),
        ("title: Sample", "title: 12345", "title"),
        ("schema_version: 1", "schema_version: 99", "newer version"),
        ("schema_version: 1\n", "", "schema_version"),
        ("id: ", "id: 00000000-0000-0000-0000-000000000000\nold_id: ", "filename"),
    ],
)
def test_invalid_file_is_reported_and_left_untouched(
    client: TestClient, workspace: Path, replace: str, with_: str, reason: str
) -> None:
    note, healthy = create(client), create(client, title="Healthy")
    path = note_path(workspace, note)
    path.write_text(path.read_text().replace(replace, with_))
    before = path.read_bytes()
    url = f"/api/notes/{note['id']}"

    response = client.get(url)
    assert response.status_code == 409
    assert reason in response.json()["detail"]
    assert "secret" not in response.text and "12345" not in response.text
    revision = {"If-Match": files.revision_of(before)}
    assert client.put(url, json={"title": "x", "body": ""}, headers=revision).status_code == 409
    assert client.delete(url, headers=revision).status_code == 409

    report = client.post("/api/maintenance/rebuild").json()["problems"]
    assert [item["path"] for item in report] == [f"notes/{note['id']}.md"]
    assert [item["id"] for item in client.get("/api/notes").json()] == [healthy["id"]]
    assert path.read_bytes() == before


def test_interrupted_save_keeps_old_content(
    client: TestClient, workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    note = create(client)
    path = note_path(workspace, note)
    before = path.read_bytes()

    def fail(*_: object) -> None:
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", fail)
        with pytest.raises(OSError):
            client.put(f"/api/notes/{note['id']}", json={"title": "x", "body": ""}, headers=if_match(note))

    assert path.read_bytes() == before
    assert list(path.parent.iterdir()) == [path]


def test_leftover_temporary_file_is_reported_and_kept(client: TestClient, workspace: Path) -> None:
    note = create(client)
    leftover = note_path(workspace, note).parent / f".{note['id']}.md.abc.tmp"
    leftover.write_text("partial")

    assert "interrupted save" in problems(client)[f"notes/{leftover.name}"]
    client.post("/api/maintenance/rebuild")
    assert leftover.read_text() == "partial"


def test_verify_detects_external_changes_and_rebuild_fixes_them(client: TestClient, workspace: Path) -> None:
    changed, removed = create(client, title="One"), create(client, title="Two")
    path = note_path(workspace, changed)
    path.write_text(path.read_text().replace("title: One", "title: Edited"))
    note_path(workspace, removed).unlink()

    assert set(problems(client)) == {f"notes/{changed['id']}.md", f"notes/{removed['id']}.md"}
    client.post("/api/maintenance/rebuild")
    assert problems(client) == {}
    assert [item["title"] for item in client.get("/api/notes").json()] == ["Edited"]


@pytest.mark.parametrize("damage", ["delete", "corrupt", "other version"])
def test_index_is_recreated_at_startup(client: TestClient, workspace: Path, damage: str) -> None:
    create(client)
    before = client.get("/api/notes").json()
    database = workspace / INDEX_PATH
    if damage == "delete":
        database.unlink()
    elif damage == "corrupt":
        database.write_bytes(b"not a database" * 100)
    else:
        connection = sqlite3.connect(database)
        connection.executescript("DROP TABLE objects; CREATE TABLE objects (x); PRAGMA user_version = 99;")
        connection.close()

    settings = Settings(env=AppEnv.TEST, dev_auth_bypass=True, workspace_dir=workspace)
    with TestClient(create_app(settings)) as restarted:
        assert restarted.get("/api/notes").json() == before


def test_failed_index_update_keeps_the_save_and_recovers(
    client: TestClient, workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*_: object) -> None:
        raise sqlite3.OperationalError("locked")

    with monkeypatch.context() as patch:
        patch.setattr("toc.index.Index.upsert", fail)
        note = create(client)

    assert note_path(workspace, note).exists()
    assert [item["id"] for item in client.get("/api/notes").json()] == [note["id"]]


def test_notes_require_authentication(workspace: Path) -> None:
    with TestClient(create_app(Settings(env=AppEnv.TEST, workspace_dir=workspace))) as client:
        url = f"/api/notes/{uuid4()}"
        for method, path in [
            ("get", "/api/notes"),
            ("post", "/api/notes"),
            ("get", url),
            ("put", url),
            ("delete", url),
            ("get", "/api/maintenance/verify"),
            ("post", "/api/maintenance/rebuild"),
        ]:
            assert client.request(method, path).status_code == 401, (method, path)


@pytest.mark.parametrize(
    "payload", [rb'{"title":"a\ud800"}', rb'{"title":"a","body":"\ud800"}', rb'{"title":"a","\ud800":1}']
)
def test_rejects_unencodable_text(client: TestClient, payload: bytes) -> None:
    response = client.post("/api/notes", content=payload, headers={"Content-Type": "application/json"})
    assert response.status_code == 422
    assert client.get("/api/notes").json() == []

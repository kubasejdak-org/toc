from datetime import date, timedelta
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from toc import files
from toc.focus import build_focus
from toc.models import Priority, TaskStatus, TaskSummary

TODAY = date(2026, 12, 11)


def make(client: TestClient, title: str, **fields: Any) -> dict[str, Any]:
    response = client.post("/api/tasks", json={"title": title, **fields})
    assert response.status_code == 201
    result: dict[str, Any] = response.json()
    return result


def titles(response: Any) -> list[str]:
    return sorted(item["title"] for item in response.json())


def focus(client: TestClient, today: date = TODAY) -> dict[str, list[str]]:
    data = client.get("/api/focus", params={"today": today.isoformat()}).json()
    return {name: sorted(task["title"] for task in tasks) for name, tasks in data.items()}


def test_planning_fields_round_trip_and_are_native_yaml_dates(client: TestClient, workspace: Path) -> None:
    task = make(
        client, "Plan", due_date="2026-12-24", scheduled_date="2026-12-20", day_preference="weekend", flagged=True
    )
    assert (task["due_date"], task["scheduled_date"], task["day_preference"], task["flagged"]) == (
        "2026-12-24",
        "2026-12-20",
        "weekend",
        True,
    )
    text = (workspace / "tasks" / f"{task['id']}.md").read_text()
    assert "due_date: 2026-12-24\n" in text  # Not quoted, so other tools read it as a date.
    assert client.get(f"/api/tasks/{task['id']}").json() == task


def test_invalid_planning_fields_are_rejected(client: TestClient) -> None:
    assert client.post("/api/tasks", json={"title": "x", "due_date": "tomorrow"}).status_code == 422
    assert client.post("/api/tasks", json={"title": "x", "day_preference": "someday"}).status_code == 422


def test_list_hides_completed_tasks_unless_asked(client: TestClient) -> None:
    make(client, "open", status="backlog")
    make(client, "finished", status="done")
    assert titles(client.get("/api/tasks")) == ["open"]
    assert titles(client.get("/api/tasks", params={"include_done": True})) == ["finished", "open"]
    assert titles(client.get("/api/tasks", params={"status": "done"})) == ["finished"]


def test_list_filters_by_status_and_priority(client: TestClient) -> None:
    make(client, "a", status="backlog", priority="high")
    make(client, "b", status="backlog", priority="low")
    make(client, "c", status="in_progress", priority="high")
    make(client, "d", status="done", priority="high")
    assert titles(client.get("/api/tasks", params={"status": "backlog"})) == ["a", "b"]
    assert titles(client.get("/api/tasks", params={"priority": "high"})) == ["a", "c"]
    assert titles(
        client.get("/api/tasks", params=[("status", "backlog"), ("status", "done"), ("priority", "high")])
    ) == [
        "a",
        "d",
    ]
    assert client.get("/api/tasks", params={"status": "bogus"}).status_code == 422


def test_list_reflects_updates_and_deletes(client: TestClient) -> None:
    task = make(client, "t", status="backlog")
    headers = {"If-Match": f'"{task["revision"]}"'}
    updated = client.put(
        f"/api/tasks/{task['id']}", json={"title": "t", "status": "done", "flagged": True}, headers=headers
    ).json()
    assert client.get("/api/tasks").json() == []
    client.delete(f"/api/tasks/{task['id']}", headers={"If-Match": f'"{updated["revision"]}"'})
    assert client.get("/api/tasks", params={"include_done": True}).json() == []


def test_focus_separates_overdue_today_scheduled_and_flagged(client: TestClient) -> None:
    yesterday, tomorrow = TODAY - timedelta(days=1), TODAY + timedelta(days=1)
    make(client, "overdue", due_date=yesterday.isoformat(), status="backlog")
    make(client, "due today", due_date=TODAY.isoformat(), status="backlog")
    make(client, "scheduled", scheduled_date=TODAY.isoformat(), status="backlog")
    make(client, "flag", flagged=True, status="backlog")
    make(client, "later", due_date=tomorrow.isoformat(), scheduled_date=tomorrow.isoformat(), status="backlog")
    make(client, "done and late", due_date=yesterday.isoformat(), flagged=True, status="done")
    assert focus(client) == {
        "overdue": ["overdue"],
        "due_today": ["due today"],
        "scheduled_today": ["scheduled"],
        "flagged": ["flag"],
    }


def test_focus_depends_on_the_day_given(client: TestClient) -> None:
    make(client, "deadline", due_date="2026-12-11", status="backlog")
    assert focus(client, date(2026, 12, 10))["due_today"] == []
    assert focus(client, date(2026, 12, 12))["overdue"] == ["deadline"]
    assert client.get("/api/focus").status_code == 422


def test_a_task_can_be_in_several_focus_lists() -> None:
    task = TaskSummary(
        id="00000000-0000-0000-0000-000000000001",  # type: ignore[arg-type]
        title="both",
        created_at="2026-12-01T00:00:00Z",  # type: ignore[arg-type]
        updated_at="2026-12-01T00:00:00Z",  # type: ignore[arg-type]
        revision="r",
        status=TaskStatus.BACKLOG,
        priority=Priority.NORMAL,
        due_date=TODAY,
        scheduled_date=TODAY,
        day_preference="any",  # type: ignore[arg-type]
        flagged=True,
    )
    result = build_focus([task], TODAY)
    assert [len(result.due_today), len(result.scheduled_today), len(result.flagged), len(result.overdue)] == [
        1,
        1,
        1,
        0,
    ]


def test_older_task_files_without_planning_fields_still_load(client: TestClient, workspace: Path) -> None:
    task = make(client, "old", status="backlog")
    path = workspace / "tasks" / f"{task['id']}.md"
    meta, body = files.parse_markdown(path.read_bytes())
    for field in ("due_date", "scheduled_date", "day_preference", "flagged"):
        meta.pop(field)
    path.write_bytes(files.render_markdown(meta, body))
    assert client.post("/api/maintenance/rebuild").json() == {"problems": []}
    assert titles(client.get("/api/tasks")) == ["old"]

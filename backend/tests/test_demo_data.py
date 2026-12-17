from datetime import date
from pathlib import Path

from fastapi.testclient import TestClient

from toc.config import AppEnv, Settings
from toc.demo_data import seed_demo_data
from toc.main import create_app
from toc.models import CaptureInput
from toc.store import Store

TODAY = date(2026, 12, 17)


def _open(workspace: Path) -> Store:
    store = Store(workspace)
    store.open()
    return store


def test_seeds_an_empty_workspace(workspace: Path) -> None:
    store = _open(workspace)

    assert seed_demo_data(store, TODAY) is True

    assert store.list_notes() and store.list_inbox() and store.list_tasks()
    focus = store.focus(TODAY)
    assert focus.overdue and focus.due_today and focus.scheduled_today and focus.flagged
    assert store.get_scratchpad().body


def test_never_touches_a_workspace_with_content(workspace: Path) -> None:
    store = _open(workspace)
    store.create_capture(CaptureInput(body="mine"))

    assert seed_demo_data(store, TODAY) is False

    assert [item.id for item in store.list_inbox()] and not store.list_tasks()


def test_seeds_only_once_per_start(workspace: Path) -> None:
    store = _open(workspace)
    seed_demo_data(store, TODAY)
    count = len(store.list_tasks())

    assert seed_demo_data(store, TODAY) is False
    assert len(store.list_tasks()) == count


def test_enabled_by_setting_and_off_by_default(tmp_path: Path) -> None:
    on = Settings(env=AppEnv.TEST, dev_auth_bypass=True, workspace_dir=tmp_path / "on", demo_data=True)
    off = Settings(env=AppEnv.TEST, dev_auth_bypass=True, workspace_dir=tmp_path / "off")

    with TestClient(create_app(on)) as client:
        assert client.get("/api/tasks").json()
    with TestClient(create_app(off)) as client:
        assert client.get("/api/tasks").json() == []

from pathlib import Path

from fastapi.testclient import TestClient

from toc.config import AppEnv, Settings
from toc.main import create_app


def _client(tmp_path: Path, dist: Path | None) -> TestClient:
    settings = Settings(env=AppEnv.TEST, dev_auth_bypass=True, workspace_dir=tmp_path / "ws", frontend_dist_dir=dist)
    return TestClient(create_app(settings))


def _dist(tmp_path: Path) -> Path:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>app</title>")
    (dist / "assets" / "app.js").write_text("console.log(1)")
    return dist


def test_serves_index_and_assets(tmp_path: Path) -> None:
    client = _client(tmp_path, _dist(tmp_path))
    index = client.get("/")
    assert index.status_code == 200 and "<title>app</title>" in index.text
    assert index.headers["cache-control"] == "no-cache"
    assert client.get("/assets/app.js").status_code == 200


def test_client_routes_fall_back_to_index(tmp_path: Path) -> None:
    client = _client(tmp_path, _dist(tmp_path))
    response = client.get("/tasks/focus")
    assert response.status_code == 200 and "<title>app</title>" in response.text


def test_missing_assets_and_unknown_api_routes_stay_404(tmp_path: Path) -> None:
    client = _client(tmp_path, _dist(tmp_path))
    assert client.get("/assets/missing.js").status_code == 404
    assert client.get("/api/nope").status_code == 404


def test_api_is_not_shadowed(tmp_path: Path) -> None:
    client = _client(tmp_path, _dist(tmp_path))
    assert client.get("/api/health").json()["status"] == "ok"


def test_api_still_requires_authorization(tmp_path: Path) -> None:
    settings = Settings(
        env=AppEnv.TEST, dev_auth_bypass=False, workspace_dir=tmp_path / "ws", frontend_dist_dir=_dist(tmp_path)
    )
    assert TestClient(create_app(settings)).get("/api/health").status_code == 401


def test_not_built_page_when_dist_has_no_index(tmp_path: Path) -> None:
    client = _client(tmp_path, tmp_path / "empty")
    assert "not been built" in client.get("/").text

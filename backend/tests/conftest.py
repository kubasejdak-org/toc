from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from toc.config import AppEnv, Settings
from toc.main import create_app


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    return tmp_path / "workspace"


@pytest.fixture
def client(workspace: Path) -> Iterator[TestClient]:
    settings = Settings(env=AppEnv.TEST, dev_auth_bypass=True, workspace_dir=workspace)
    with TestClient(create_app(settings)) as client:
        yield client

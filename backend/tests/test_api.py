import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from toc.config import AppEnv, Settings
from toc.main import create_app


def test_health_ok_with_dev_bypass() -> None:
    client = TestClient(create_app(Settings(env=AppEnv.TEST, dev_auth_bypass=True)))
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_denied_without_authentication() -> None:
    client = TestClient(create_app(Settings(env=AppEnv.TEST, dev_auth_bypass=False)))
    assert client.get("/api/health").status_code == 401


def test_bypass_rejected_in_production() -> None:
    with pytest.raises(ValidationError):
        Settings(env=AppEnv.PRODUCTION, dev_auth_bypass=True)


def test_default_environment_is_production() -> None:
    assert Settings().env == AppEnv.PRODUCTION

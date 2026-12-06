import time

import pytest
from fastapi.testclient import TestClient

from app.core import Settings
from app.main import create_app

@pytest.fixture(autouse=True)
def isolate_optional_image_services(monkeypatch):
    # Local deployment may use Qwen by default. Unit tests must not inspect or
    # release a real workstation service unless the test explicitly opts in.
    monkeypatch.setenv('LPS_EXPERIMENTAL_IMAGES','false')
    monkeypatch.setenv('LPS_IMAGE_DEFAULT_PROVIDER','sdxl')
    monkeypatch.setenv('LPS_IMAGE_STUDY_ENABLED','false')


@pytest.fixture
def settings(tmp_path):
    return Settings(data_dir=tmp_path / "data", provider="mock", image_provider="mock", api_token="")


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    with TestClient(app) as client:
        yield client


@pytest.fixture
def brief():
    return {"name": "Локальный AI", "topic": "Возможности локального искусственного интеллекта", "audience": "Команда продукта", "slide_count": 6, "language": "ru", "style": "editorial"}


def wait_run(client, project_id, timeout=15):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        runs = client.get(f"/api/projects/{project_id}/runs").json()
        if runs and runs[0]["status"] not in ("queued", "running"):
            return runs[0]
        time.sleep(0.03)
    raise AssertionError("Generation did not reach a terminal state")


@pytest.fixture
def generated(client, brief):
    project = client.post("/api/projects", json=brief).json()
    assert client.post(f"/api/projects/{project['id']}/generate").status_code == 202
    assert wait_run(client, project["id"])["status"] == "completed"
    return client.get(f"/api/projects/{project['id']}").json()

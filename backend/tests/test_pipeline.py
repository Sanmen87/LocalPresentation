import asyncio

import pytest
from sqlalchemy import select

from app.db import Project, Run, Store
from app.pipeline import Pipeline
from app.providers.text import MockProvider
from conftest import wait_run


class SlowProvider(MockProvider):
    async def outline(self, brief):
        await asyncio.sleep(10)
        return await super().outline(brief)


def test_active_run_rejects_edits_and_duplicates(client, app, brief):
    app.state.pipeline.registry.providers["mock"] = SlowProvider()
    project = client.post("/api/projects", json=brief).json()
    pid = project["id"]
    run = client.post(f"/api/projects/{pid}/generate").json()
    assert client.post(f"/api/projects/{pid}/generate").status_code == 409
    assert client.put(f"/api/projects/{pid}/brief", json={**brief, "revision": 1}).status_code == 409
    assert client.post(f"/api/runs/{run['id']}/cancel").status_code == 200
    assert wait_run(client, pid)["status"] == "cancelled"
    app.state.pipeline.registry.providers["mock"] = MockProvider()
    assert client.post(f"/api/runs/{run['id']}/resume").status_code == 202
    assert wait_run(client, pid)["status"] == "completed"
    assert client.post(f"/api/runs/{run['id']}/resume").status_code == 409


async def test_resource_manager_serializes_provider_groups():
    from app.resources import ResourceManager
    resources = ResourceManager()
    count = 0
    maximum = 0

    async def work():
        nonlocal count, maximum
        async with resources.lease(MockProvider()):
            count += 1
            maximum = max(maximum, count)
            await asyncio.sleep(0.02)
            count -= 1
    await asyncio.gather(work(), work(), work())
    assert maximum == 1
    assert resources.active_provider is None


async def test_interrupted_run_resumes_saved_outline(settings, brief):
    store = Store(settings.data_dir)
    store.migrate()
    from app.schemas import Brief
    outline = await MockProvider().outline(Brief.model_validate(brief))
    with store.session.begin() as session:
        project = Project(brief=brief)
        session.add(project)
        session.flush()
        run = Run(project_id=project.id, input=brief, provider="mock", status="running", stage="compose", progress=33, artifacts={"outline": outline.model_dump(mode="json")}, attempts={"outline": 1})
        session.add(run)
        session.flush()
        run_id = run.id
    store.recover()
    with store.session() as session:
        assert session.get(Run, run_id).status == "interrupted"
    pipeline = Pipeline(store, settings)

    class FailIfCalled(MockProvider):
        async def outline(self, _):
            raise AssertionError("Completed outline should not run again")

    pipeline.registry.providers["mock"] = FailIfCalled()
    pipeline.resume(run_id)
    await asyncio.gather(*pipeline.tasks.values())
    with store.session() as session:
        run = session.get(Run, run_id)
        assert run.status == "completed"
        assert run.attempts["outline"] == 1
        assert set(run.artifacts) == {"outline", "compose", "render"}
    store.engine.dispose()


def test_failed_provider_preserves_previous_presentation(client, app, generated):
    class Broken(MockProvider):
        async def outline(self, brief):
            raise RuntimeError("Intentional provider failure")
    app.state.pipeline.registry.providers["mock"] = Broken()
    pid = generated["id"]
    client.post(f"/api/projects/{pid}/generate")
    run = wait_run(client, pid)
    assert run["status"] == "failed"
    assert "Intentional provider failure" in run["error"]
    assert client.get(f"/api/projects/{pid}").json()["presentation"] == generated["presentation"]


def test_resume_rejects_changed_brief(client, app, brief):
    app.state.pipeline.registry.providers["mock"] = SlowProvider()
    project = client.post("/api/projects", json=brief).json()
    pid = project["id"]
    run = client.post(f"/api/projects/{pid}/generate").json()
    client.post(f"/api/runs/{run['id']}/cancel")
    client.put(f"/api/projects/{pid}/brief", json={**brief, "name": "Изменённый проект", "revision": 1})
    assert client.post(f"/api/runs/{run['id']}/resume").status_code == 409

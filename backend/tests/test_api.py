import json
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import create_app
from conftest import wait_run


def test_health_and_project_validation(client, brief):
    assert client.get("/api/health").json()["mock"] is True
    assert client.post("/api/projects", json={**brief, "slide_count": 101}).status_code == 422
    assert client.post("/api/projects", json={**brief, "topic": " "}).status_code == 422
    assert client.get(f"/api/projects/{uuid4()}").status_code == 404
    assert client.get("/api/projects/not-a-uuid").status_code == 422


def test_project_list_exposes_first_slide_for_cover(client, generated):
    row = next(item for item in client.get('/api/projects').json() if item['id'] == generated['id'])
    assert row['preview_slide_id'] == generated['presentation']['slides'][0]['id']
    assert row['presentation'] is None


def test_generate_edit_regenerate(client, generated):
    project_id = generated["id"]
    deck = generated["presentation"]
    assert len(deck["slides"]) == 6
    assert deck["generation"]["provider"] == "mock"
    title = next(element for element in deck["slides"][0]["elements"] if element["role"] == "title")
    title["text"] = "Обновлённый заголовок"
    deck["slides"][0]["title"] = title["text"]
    deck["slides"][0]["notes"] = "Новые заметки"
    payload = {"revision": generated["revision"], "presentation": deck}
    response = client.put(f"/api/projects/{project_id}/presentation", json=payload)
    assert response.status_code == 200
    assert response.json()["revision"] == generated["revision"] + 1
    assert client.put(f"/api/projects/{project_id}/presentation", json=payload).status_code == 409
    assert "Обновлённый заголовок" in client.get(f"/api/projects/{project_id}/preview").text
    assert client.post(f"/api/projects/{project_id}/generate").status_code == 202
    assert wait_run(client, project_id)["status"] == "completed"
    regenerated = client.get(f"/api/projects/{project_id}").json()["presentation"]
    assert regenerated["slides"][0]["id"] == deck["slides"][0]["id"]
    assert regenerated["slides"][0]["title"] != "Обновлённый заголовок"


def test_edit_brief_and_export(client, generated):
    pid = generated["id"]
    response = client.put(f"/api/projects/{pid}/brief", json={**generated["brief"], "name": "Новая версия", "revision": generated["revision"]})
    assert response.status_code == 200
    assert response.json()["brief"]["name"] == "Новая версия"
    assert client.get(f"/api/projects/{pid}/export/json").json()["schema_version"] == "1.15"
    html = client.get(f"/api/projects/{pid}/export/html")
    assert "attachment" in html.headers["content-disposition"]
    assert html.text.count('<section class="slide"') == 6
    assert client.get(f"/api/projects/{pid}/export/pptx").status_code == 404


def test_restart_repairs_mirrors_and_preserves_project(settings, brief):
    app1 = create_app(settings)
    with TestClient(app1) as first:
        project = first.post("/api/projects", json=brief).json()
        pid = project["id"]
        first.post(f"/api/projects/{pid}/generate")
        assert wait_run(first, pid)["status"] == "completed"
        expected = first.get(f"/api/projects/{pid}").json()
    mirror = settings.data_dir / "projects" / pid / "presentation.json"
    mirror.write_text("corrupted", encoding="utf-8")
    with TestClient(create_app(settings)) as second:
        assert second.get(f"/api/projects/{pid}").json() == expected
        assert json.loads(mirror.read_text(encoding="utf-8")) == expected["presentation"]


def test_origin_host_and_auth(settings, brief):
    token_settings = settings.model_copy(update={"api_token": "test-local-token"})
    with TestClient(create_app(token_settings)) as client:
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/projects").status_code == 401
        headers = {"Authorization": "Bearer test-local-token"}
        assert client.get("/api/projects", headers=headers).status_code == 200
        assert client.post("/api/projects", json=brief, headers={**headers, "Origin": "https://evil.example"}).status_code == 403
        assert client.get("/api/health", headers={"Host": "evil.example"}).status_code == 400
        assert client.post("/api/projects", json=brief, headers={**headers, "Origin": "http://127.0.0.1:5173"}).status_code == 201


def test_ir_cannot_cross_projects_or_render_scripts(client, generated):
    deck = generated["presentation"]
    deck["project_id"] = str(uuid4())
    response = client.put(f"/api/projects/{generated['id']}/presentation", json={"revision": generated["revision"], "presentation": deck})
    assert response.status_code == 422
    deck["project_id"] = generated["id"]
    deck["slides"][0]["elements"][0]["text"] = '<script>alert("unsafe")</script>'
    response = client.put(f"/api/projects/{generated['id']}/presentation", json={"revision": generated["revision"], "presentation": deck})
    assert response.status_code == 200
    html = client.get(f"/api/projects/{generated['id']}/preview").text
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert "default-src 'none'" in html


def test_sse_stream_contains_terminal_snapshot(client, generated):
    run = client.get(f"/api/projects/{generated['id']}/runs").json()[0]
    response = client.get(f"/api/runs/{run['id']}/events")
    assert response.headers["content-type"].startswith("text/event-stream")
    assert "event: progress" in response.text
    assert '"status": "completed"' in response.text


def test_body_limit_also_applies_to_chunked_requests(client):
    def chunks():
        for _ in range(80):
            yield b"x" * 65536
    assert client.post("/api/projects", content=chunks(), headers={"Content-Type": "application/json"}).status_code == 413

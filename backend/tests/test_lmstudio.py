import json

import httpx
import pytest
from pydantic import ValidationError

from app.core import Settings
from app.providers.lmstudio import LMStudioProvider
from app.providers.text import MockProvider, ProviderRegistry
from app.schemas import Brief


def model(loaded=False, vision=True):
    return {"key": "gemma-test", "type": "llm", "display_name": "Test Gemma", "capabilities": {"vision": vision},
            "loaded_instances": [{"id": "gemma-instance", "config": {"context_length": 8192}}] if loaded else []}


def mock_client(monkeypatch, handler):
    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: original(transport=httpx.MockTransport(handler), **kw))


async def test_rendered_slide_review_uses_vision_and_repairs_without_retransmitting_image(settings, monkeypatch):
    calls = []
    def handle(request):
        if request.url.path == '/api/v1/models': return httpx.Response(200, json={'models': [model(True)]})
        data = json.loads(request.content); calls.append(data)
        assert data['response_format']['json_schema']['name'] == 'VisualReview'
        value = '{}' if len(calls) == 1 else '{"issues":[],"summary":"No visible issue"}'
        return httpx.Response(200, json={'choices': [{'message': {'content': value}}]})
    mock_client(monkeypatch, handle)
    provider = LMStudioProvider(settings.model_copy(update={'lmstudio_model': 'gemma-test'}))
    result = await provider.review_slide(b'image-preview', 'image/jpeg', {'approved_slide': {'title': 'Approved'}, 'scene': {'kind': 'text'}})
    assert not result.issues and len(calls) == 2
    assert calls[0]['messages'][1]['content'][1]['image_url']['url'].startswith('data:image/jpeg;base64,')
    assert 'image_url' not in json.dumps(calls[1]['messages'])
    await provider.release(); assert provider.unload_verified is None


async def test_rendered_slide_review_rejects_nonvision_model(settings, monkeypatch):
    def handle(request):
        assert request.url.path == '/api/v1/models'
        return httpx.Response(200, json={'models': [model(True, vision=False)]})
    mock_client(monkeypatch, handle)
    provider = LMStudioProvider(settings.model_copy(update={'lmstudio_model': 'gemma-test'}))
    with pytest.raises(ValueError, match='vision support'):
        await provider.review_slide(b'image', 'image/jpeg', {})


@pytest.mark.parametrize('mode,expected', [('off', 'none'), ('auto', None)])
async def test_reasoning_is_request_scoped_and_capability_checked(settings, monkeypatch, mode, expected):
    brief = Brief(name='Lecture', topic='Create teaching slides', slide_count=1)
    outline = await MockProvider().outline(brief)
    def handle(request):
        if request.url.path == '/api/v1/models':
            entry = model(loaded=True)
            entry['capabilities']['reasoning'] = {'allowed_options': ['off', 'on'], 'default': 'on'}
            return httpx.Response(200, json={'models': [entry]})
        assert request.url.path == '/v1/chat/completions'
        data = json.loads(request.content)
        assert data.get('reasoning_effort') == expected
        assert data['response_format']['json_schema']['schema']['properties']['slides']['minItems'] == 1
        assert data['response_format']['json_schema']['schema']['properties']['slides']['maxItems'] == 1
        return httpx.Response(200, json={'choices': [{'message': {'content': outline.model_dump_json()}, 'finish_reason': 'stop'}]})
    mock_client(monkeypatch, handle)
    provider = LMStudioProvider(settings.model_copy(update={'lmstudio_model': 'gemma-test', 'lmstudio_reasoning': mode}))
    assert await provider.outline(brief) == outline
    await provider.release()  # No unload/configuration change of the user-owned instance.


async def test_lmstudio_repairs_checks_count_and_unloads_only_owned(settings, monkeypatch):
    brief = Brief(name="Test", topic="Local models", slide_count=3)
    outline = await MockProvider().outline(brief)
    loaded, completions = False, 0
    calls = []

    def handle(request):
        nonlocal loaded, completions
        calls.append(request.url.path)
        assert request.headers["authorization"] == "Bearer local-test-key"
        if request.url.path == "/api/v1/models":
            return httpx.Response(200, json={"models": [model(loaded)]})
        data = json.loads(request.content)
        if request.url.path == "/api/v1/models/load":
            assert data["context_length"] == 8192
            loaded = True
            return httpx.Response(200, json={"instance_id": "gemma-instance"})
        if request.url.path == "/v1/chat/completions":
            completions += 1
            assert data["model"] == "gemma-instance"
            assert data["response_format"]["json_schema"]["schema"]["type"] == "object"
            assert data["response_format"]["json_schema"]["strict"] is True
            return httpx.Response(200, json={"choices": [{"message": {"content": "{}" if completions == 1 else outline.model_dump_json()}, "finish_reason": "stop"}]})
        if request.url.path == "/api/v1/models/unload":
            assert data == {"instance_id": "gemma-instance"}
            loaded = False
            return httpx.Response(200, json=data)
        raise AssertionError(request.url.path)

    mock_client(monkeypatch, handle)
    provider = LMStudioProvider(Settings(data_dir=settings.data_dir, lmstudio_model="gemma-test", lmstudio_api_key="local-test-key"))
    assert await provider.outline(brief) == outline
    assert completions == 2
    await provider.release()
    assert provider.unload_verified is True
    assert "/api/v1/models/download" not in calls


async def test_lmstudio_reuses_user_instance_and_never_unloads_it(settings, monkeypatch):
    brief = Brief(name="Test", topic="Local models")
    outline = await MockProvider().outline(brief)
    calls = []
    def handle(request):
        calls.append(request.url.path)
        if request.url.path == "/api/v1/models":
            return httpx.Response(200, json={"models": [model(True)]})
        assert request.url.path == "/v1/chat/completions"
        return httpx.Response(200, json={"choices": [{"message": {"content": outline.model_dump_json()}}]})
    mock_client(monkeypatch, handle)
    provider = LMStudioProvider(settings.model_copy(update={"lmstudio_model": "gemma-test"}))
    await provider.outline(brief)
    await provider.release()
    assert provider.unload_verified is None
    assert "/api/v1/models/load" not in calls
    assert "/api/v1/models/unload" not in calls


@pytest.mark.parametrize("models,error", [([], "not installed"), ([model(), {**model(True), "key": "other-model"}], "Another model is loaded")])
async def test_missing_model_and_busy_memory_fail_without_loading(settings, monkeypatch, models, error):
    calls = []
    def handle(request):
        calls.append(request.url.path)
        return httpx.Response(200, json={"models": models})
    mock_client(monkeypatch, handle)
    provider = LMStudioProvider(settings.model_copy(update={"lmstudio_model": "gemma-test"}))
    with pytest.raises(ValueError, match=error):
        await provider.outline(Brief(name="Test", topic="Local models"))
    assert calls == ["/api/v1/models"]


async def test_vision_uses_inline_image_and_validates_capability(settings, monkeypatch):
    image = b"\x89PNG\r\n\x1a\nfixture"
    answer = {"description": "A green shape", "palette": ["#00AA00"], "contains_text": False, "text_language": "none"}
    def handle(request):
        if request.url.path == "/api/v1/models":
            return httpx.Response(200, json={"models": [model(True)]})
        data = json.loads(request.content)
        content = data["messages"][-1]["content"]
        assert content[1]["image_url"]["url"].startswith("data:image/png;base64,")
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(answer)}}]})
    mock_client(monkeypatch, handle)
    provider = LMStudioProvider(settings.model_copy(update={"lmstudio_model": "gemma-test"}))
    assert (await provider.analyze_image(image)).description == "A green shape"
    with pytest.raises(ValueError, match="at most 1 MiB"):
        await provider.analyze_image(b"not an image")


async def test_non_vision_model_is_rejected_before_inference(settings, monkeypatch):
    calls = []
    def handle(request):
        calls.append(request.url.path)
        return httpx.Response(200, json={"models": [model(vision=False)]})
    mock_client(monkeypatch, handle)
    provider = LMStudioProvider(settings.model_copy(update={"lmstudio_model": "gemma-test"}))
    with pytest.raises(ValueError, match="vision support"):
        await provider.analyze_image(b"\x89PNG\r\n\x1a\nfixture")
    assert calls == ["/api/v1/models"]


async def test_discovery_does_not_load_model_and_handles_connection_error(settings, monkeypatch):
    def handle(request):
        assert request.url.path == "/api/v1/models"
        return httpx.Response(200, json={"models": [model()]})
    mock_client(monkeypatch, handle)
    provider = LMStudioProvider(settings.model_copy(update={"lmstudio_model": "gemma-test"}))
    status = await provider.status()
    assert status["vision"] is True and status["loaded"] is False


async def test_connection_and_auth_errors_are_reported_without_secrets(settings, monkeypatch):
    def handle(request):
        return httpx.Response(401, json={"error": "authentication required"})
    mock_client(monkeypatch, handle)
    provider = LMStudioProvider(Settings(data_dir=settings.data_dir, lmstudio_model="gemma-test", lmstudio_api_key="private-test-key"))
    status = await provider.status()
    assert status["connected"] is False
    assert "LPS_LMSTUDIO_API_KEY" in status["error"]
    assert "private-test-key" not in str(status)


async def test_interrupted_load_never_claims_verified_cleanup(settings, monkeypatch):
    from app.resources import ResourceManager
    calls = []
    def handle(request):
        calls.append(request.url.path)
        if request.url.path == "/api/v1/models":
            return httpx.Response(200, json={"models": [model()]})
        assert request.url.path == "/api/v1/models/load"
        raise httpx.ReadTimeout("Load response timed out", request=request)
    mock_client(monkeypatch, handle)
    provider = LMStudioProvider(settings.model_copy(update={"lmstudio_model": "gemma-test"}))
    resources = ResourceManager()
    with pytest.raises(httpx.ReadTimeout):
        async with resources.lease(provider):
            await provider.outline(Brief(name="Test", topic="Local models"))
    assert provider.unload_verified is False
    assert resources.release_warning is not None
    assert "/api/v1/models/unload" not in calls  # No confirmed instance ownership.


def test_pipeline_persists_lmstudio_model_and_system_reports_vision(settings, brief):
    from fastapi.testclient import TestClient
    from app.main import create_app
    from conftest import wait_run

    class LocalFake(MockProvider):
        name = "lmstudio"
        async def status(self):
            return {"connected": True, "model_available": True, "vision": True, "loaded": False, "display_name": "Test Gemma", "error": None}

    selected = settings.model_copy(update={"provider": "lmstudio", "lmstudio_model": "gemma-test", "ollama_model": "wrong-model"})
    app = create_app(selected)
    with TestClient(app) as client:
        app.state.pipeline.registry.providers["lmstudio"] = LocalFake()
        system = client.get("/api/system").json()
        assert system["provider"] == "lmstudio" and system["model"] == "gemma-test"
        assert system["mock"] is False and system["provider_status"]["vision"] is True
        project = client.post("/api/projects", json=brief).json()
        run = client.post(f"/api/projects/{project['id']}/generate").json()
        assert run["provider"] == "lmstudio" and run["model"] == "gemma-test"
        assert wait_run(client, project["id"])["status"] == "completed"
        deck = client.get(f"/api/projects/{project['id']}").json()["presentation"]
        assert deck["generation"]["provider"] == "lmstudio"
        assert deck["generation"]["model"] == "gemma-test"


@pytest.mark.parametrize("url", ["https://example.com", "http://127.0.0.1.evil.example", "http://localhost:1234/v1", "http://user:secret@localhost:1234"])
def test_lmstudio_remains_local_only(url):
    with pytest.raises(ValidationError):
        Settings(lmstudio_url=url)


def test_provider_selection_reports_correct_model(settings):
    selected = settings.model_copy(update={"provider": "lmstudio", "lmstudio_model": "gemma-test", "ollama_model": "wrong-model"})
    assert selected.selected_model == "gemma-test"
    assert ProviderRegistry(selected).get("lmstudio").name == "lmstudio"

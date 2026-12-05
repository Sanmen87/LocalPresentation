import json

import httpx
import pytest

from app.providers.text import MockProvider, OllamaProvider
from app.schemas import Brief


async def test_ollama_repairs_json_and_unloads_model(settings, monkeypatch):
    brief = Brief(name="Test deck", topic="Local inference", language="en")
    outline = await MockProvider().outline(brief)
    calls = []
    chat_calls = 0

    def handle(request):
        nonlocal chat_calls
        calls.append(request.url.path)
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "test:latest"}]})
        if request.url.path == "/api/chat":
            chat_calls += 1
            data = json.loads(request.content)
            assert data["stream"] is False
            assert data["format"]["type"] == "object"
            return httpx.Response(200, json={"message": {"content": "invalid JSON" if chat_calls == 1 else outline.model_dump_json()}})
        if request.url.path == "/api/generate":
            assert json.loads(request.content)["keep_alive"] == 0
            return httpx.Response(200, json={})
        if request.url.path == "/api/ps":
            return httpx.Response(200, json={"models": []})
        raise AssertionError(request.url)

    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: original(transport=httpx.MockTransport(handle), **kw))
    provider = OllamaProvider(settings.model_copy(update={"ollama_model": "test"}))
    assert await provider.outline(brief) == outline
    assert chat_calls == 2
    await provider.release()
    assert provider.unload_verified is True
    assert "/api/pull" not in calls


async def test_ollama_missing_model_never_downloads(settings, monkeypatch):
    calls = []
    def handle(request):
        calls.append(request.url.path)
        return httpx.Response(200, json={"models": []})
    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: original(transport=httpx.MockTransport(handle), **kw))
    provider = OllamaProvider(settings.model_copy(update={"ollama_model": "missing"}))
    with pytest.raises(ValueError, match="not installed"):
        await provider.outline(Brief(name="Test", topic="Test topic"))
    assert calls == ["/api/tags"]

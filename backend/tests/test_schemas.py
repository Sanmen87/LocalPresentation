from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.core import Settings
from app.schemas import Element, Presentation


@pytest.mark.parametrize("change", [{"x": 1250}, {"font_size": 4}, {"color": "red; background:url(http://evil)"}, {"kind": "html"}, {"text": " "}, {"x": float("nan")}])
def test_ir_rejects_unsafe_or_invalid_elements(change):
    with pytest.raises(ValidationError):
        Element.model_validate({"kind": "text", "text": "Safe", "x": 0, "y": 0, "width": 100, "height": 50, **change})


def test_duplicate_ids_and_future_version_rejected(generated):
    data = generated["presentation"]
    data["schema_version"] = "2.0"
    with pytest.raises(ValidationError):
        Presentation.model_validate(data)
    data["schema_version"] = "1.0"
    data["slides"][1]["id"] = data["slides"][0]["id"]
    with pytest.raises(ValidationError):
        Presentation.model_validate(data)


@pytest.mark.parametrize("url", ["https://example.com", "http://127.0.0.1.evil.example", "http://user:pass@localhost:11434", "http://localhost:11434/path", "file:///etc/passwd"])
def test_only_local_ollama_endpoints_allowed(url):
    with pytest.raises(ValidationError):
        Settings(ollama_url=url)

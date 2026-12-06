from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict, YamlConfigSettingsSource

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LPS_", env_file=ROOT / ".env", extra="ignore")
    data_dir: Path = ROOT / "data"
    provider: str = "mock"
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = ""
    lmstudio_url: str = "http://127.0.0.1:1234"
    lmstudio_model: str = ""
    lmstudio_api_key: SecretStr = SecretStr("")
    lmstudio_context_length: int = Field(default=8192, ge=4096, le=262144)
    lmstudio_max_tokens: int = Field(default=4096, ge=256, le=16384)
    lmstudio_reasoning: Literal["off", "auto"] = "off"
    ollama_context_length: int = Field(default=8192, ge=4096, le=262144)
    inference_timeout: float = Field(default=120, ge=1, le=1800)
    max_attempts: int = Field(default=2, ge=1, le=3)
    image_provider:Literal['mock','comfyui']='comfyui'
    comfyui_url:str='http://127.0.0.1:8188'
    comfyui_owner_token:SecretStr=SecretStr('')
    qwen_comfyui_url:str='http://127.0.0.1:8189'
    qwen_owner_token:SecretStr=SecretStr('')
    experimental_images:bool=False
    image_default_provider:Literal['sdxl','qwen-image21-turbo']='sdxl'
    qwen_commercial_licensed:bool=False
    image_study_enabled:bool=False
    image_study_url:str='http://127.0.0.1:8190'
    image_study_owner_token:SecretStr=SecretStr('')
    image_timeout:float=Field(default=900,ge=15,le=3600)
    api_token: str = ""
    allowed_origins: list[str] = [
        f"http://{host}:{port}" for host in ("localhost", "127.0.0.1") for port in (5173, 8000, 8765, 8080)
    ]

    @classmethod
    def settings_customise_sources(cls, settings_cls, init_settings, env_settings, dotenv_settings, file_secret_settings):
        yaml = YamlConfigSettingsSource(settings_cls, yaml_file=os.getenv("LPS_CONFIG", str(ROOT / "config/default.yaml")))
        return init_settings, env_settings, dotenv_settings, yaml, file_secret_settings

    @field_validator("provider")
    @classmethod
    def supported_provider(cls, value):
        if value not in ("mock", "ollama", "lmstudio"):
            raise ValueError("provider must be mock, lmstudio or ollama")
        return value

    @field_validator("ollama_url", "lmstudio_url",'comfyui_url','qwen_comfyui_url','image_study_url')
    @classmethod
    def local_provider(cls, value):
        parsed = urlparse(value)
        if parsed.scheme != "http" or parsed.hostname not in ("localhost", "127.0.0.1", "::1", "host.docker.internal"):
            raise ValueError("Only local HTTP AI provider endpoints are supported")
        if parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in ("", "/"):
            raise ValueError("Expected a local AI provider origin without path or credentials")
        return value.rstrip("/")

    @property
    def selected_model(self) -> str:
        return {"mock": "", "ollama": self.ollama_model, "lmstudio": self.lmstudio_model}[self.provider]


def atomic_write(path: Path, content: str | bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".write-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content.encode("utf-8") if isinstance(content, str) else content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def write_json(path: Path, value: Any) -> None:
    atomic_write(path, json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))

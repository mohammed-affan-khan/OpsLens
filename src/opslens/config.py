import os
from pathlib import Path
from urllib.parse import urlsplit

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    data_dir: Path = ROOT / "data"
    ollama_url: str = "http://127.0.0.1:11434"
    small_model: str = "qwen3:4b"
    strong_model: str = "qwen3:4b"
    embedding_model: str = "nomic-embed-text:v1.5"
    num_ctx: int = Field(8192, ge=4096, le=32768)
    max_context_chars: int = Field(14000, ge=1000, le=24000)
    model_timeout: int = Field(120, ge=1, le=300)
    run_timeout: int = Field(420, ge=1, le=1800)
    max_tool_calls: int = Field(8, ge=1, le=20)
    top_k: int = Field(6, ge=1, le=12)
    offline: bool = True
    trusted_domains: list[str] = ["docs.teradata.com", "docs.python.org"]
    approved_urls: list[str] = []
    max_upload_mb: int = Field(50, ge=1, le=100)
    max_expanded_mb: int = Field(150, ge=1, le=500)
    max_repo_files: int = Field(3000, ge=1, le=10000)
    max_file_bytes: int = Field(1000000, ge=1024, le=5000000)

    @model_validator(mode="after")
    def local_only(self):
        u = urlsplit(self.ollama_url)
        if (
            u.scheme != "http"
            or u.hostname not in {"127.0.0.1", "::1"}
            or u.username
            or u.password
            or u.path not in {"", "/"}
            or u.query
            or u.fragment
        ):
            raise ValueError("Ollama must use a literal loopback HTTP address.")
        for name in (self.small_model, self.strong_model, self.embedding_model):
            if not name or any(x in name.lower() for x in ("cloud", "://", "/", " ")):
                raise ValueError(
                    "Only local Ollama model tags are allowed; cloud and remote names are blocked."
                )
        return self


def load_settings() -> Settings:
    raw = yaml.safe_load((ROOT / "config/settings.yaml").read_text())
    for env, field in [
        ("OPSLENS_DATA_DIR", "data_dir"),
        ("OPSLENS_MODEL", "small_model"),
        ("OPSLENS_STRONG_MODEL", "strong_model"),
        ("OPSLENS_EMBED_MODEL", "embedding_model"),
    ]:
        if env in os.environ:
            raw[field] = os.environ[env]
    if "OPSLENS_OFFLINE" in os.environ:
        raw["offline"] = os.environ["OPSLENS_OFFLINE"].lower() not in {"false", "0"}
    s = Settings(**raw)
    if not s.data_dir.is_absolute():
        s.data_dir = ROOT / s.data_dir
    return s

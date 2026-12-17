from __future__ import annotations

import os
import tempfile
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = Path(__file__).resolve().parent.parent

# Load .env from repo root or backend dir if present
load_dotenv(ROOT_DIR / ".env")
load_dotenv(BACKEND_DIR / ".env")


class Settings:
    """Application settings loaded from environment variables."""

    def __init__(self) -> None:
        self.hindsight_api_key: str = os.getenv("HINDSIGHT_API_KEY", "").strip()
        self.hindsight_base_url: str = os.getenv(
            "HINDSIGHT_BASE_URL", "https://api.hindsight.vectorize.io"
        ).strip()
        self.hindsight_bank_id: str = os.getenv(
            "HINDSIGHT_BANK_ID", "hindsoc-northwind"
        ).strip()
        self.groq_api_key: str = os.getenv("GROQ_API_KEY", "").strip()
        self.groq_model: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()
        self.groq_fallback_model: str = os.getenv(
            "GROQ_FALLBACK_MODEL", "qwen/qwen3-32b"
        ).strip()
        self.memory_backend: str = os.getenv("MEMORY_BACKEND", "auto").strip().lower()
        is_vercel = bool(os.getenv("VERCEL"))
        if is_vercel:
            self.generated_dir: Path = Path(tempfile.gettempdir()) / "hindsoc_generated"
        else:
            self.generated_dir = BACKEND_DIR / "app" / "data" / "generated"
        self.generated_dir.mkdir(parents=True, exist_ok=True)
        default_mem_path = str(self.generated_dir / "local_memory.json")
        self.local_memory_path: str = os.getenv(
            "LOCAL_MEMORY_PATH", default_mem_path
        ).strip()

    @property
    def active_memory_backend(self) -> str:
        if self.memory_backend == "local":
            return "local"
        if self.memory_backend == "hindsight":
            return "hindsight" if self.hindsight_api_key else "local"
        # auto
        return "hindsight" if self.hindsight_api_key else "local"

    @property
    def active_llm_backend(self) -> str:
        return "groq" if self.groq_api_key else "fallback"


settings = Settings()

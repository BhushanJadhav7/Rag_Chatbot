"""Centralized application configuration loaded from environment variables."""

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _resolve_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from .env with sensible defaults."""

    # Ollama
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_chat_model: str = os.getenv("OLLAMA_CHAT_MODEL", "qwen2.5:7b")
    ollama_embed_model: str = os.getenv("OLLAMA_EMBED_MODEL", "mxbai-embed-large")
    ollama_fallback_embed_model: str = os.getenv("OLLAMA_FALLBACK_EMBED_MODEL", "bge-m3")
    ollama_num_gpu: int = int(os.getenv("OLLAMA_NUM_GPU", "-1"))

    # Storage & Chunking
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "500"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "50"))
    retrieval_top_k: int = int(os.getenv("RETRIEVAL_TOP_K", "4"))
    vector_store_dir: Path = _resolve_path(os.getenv("VECTOR_STORE_DIR", "data/faiss_index"))
    upload_dir: Path = _resolve_path(os.getenv("UPLOAD_DIR", "data/uploads"))
    conversation_file: Path = _resolve_path(os.getenv("CONVERSATION_FILE", "data/conversation.json"))

    # FastAPI Backend
    api_host: str = os.getenv("API_HOST", "127.0.0.1")
    api_port: int = int(os.getenv("API_PORT", "8000"))

    # Flask Frontend
    flask_host: str = os.getenv("FLASK_HOST", "127.0.0.1")
    flask_port: int = int(os.getenv("FLASK_PORT", "5000"))
    api_base_url: str = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")

    def ensure_directories(self) -> None:
        """Create runtime data directories if they do not exist."""
        self.vector_store_dir.mkdir(parents=True, exist_ok=True)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.conversation_file.parent.mkdir(parents=True, exist_ok=True)


settings = Settings()

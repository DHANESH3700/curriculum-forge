import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _resolve_path(env_key: str, default_rel: str) -> str:
    raw = os.getenv(env_key, default_rel)
    p = Path(raw)
    if not p.is_absolute():
        p = (BASE_DIR / p).resolve()
    return str(p)


class Config:
    """Central application configuration loaded from environment variables."""

    BASE_DIR = str(BASE_DIR)
    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"
    PORT = int(os.getenv("PORT", "5000"))

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-insecure-secret-change-in-production")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", SECRET_KEY)
    JWT_EXPIRATION_HOURS = int(os.getenv("JWT_EXPIRATION_HOURS", "24"))

    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]

    DATABASE_PATH = _resolve_path("DATABASE_PATH", "database/curricuforge.db")

    # Groq Cloud API
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
    GROQ_PRIMARY_MODEL = os.getenv("GROQ_PRIMARY_MODEL", "llama-3.3-70b-versatile")
    GROQ_FAST_MODEL = os.getenv("GROQ_FAST_MODEL", "llama-3.1-8b-instant")
    GROQ_MAX_TOKENS = int(os.getenv("GROQ_MAX_TOKENS", "8192"))
    GROQ_TEMPERATURE = float(os.getenv("GROQ_TEMPERATURE", "0.4"))
    GROQ_TIMEOUT_SECONDS = int(os.getenv("GROQ_TIMEOUT_SECONDS", "60"))

    # Embeddings & Vector Stores
    EMBEDDING_MODEL = os.getenv(
        "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
    )
    VECTOR_STORE_DIR = _resolve_path("VECTOR_STORE_DIR", "vector_store")
    CHROMA_COLLECTION_NAME = os.getenv(
        "CHROMA_COLLECTION_NAME", "curricuforge_knowledge"
    )
    FAISS_INDEX_DIR = _resolve_path("FAISS_INDEX_DIR", "vector_store/faiss")
    RAG_TOP_K = int(os.getenv("RAG_TOP_K", "5"))
    RAG_CHUNK_SIZE = int(os.getenv("RAG_CHUNK_SIZE", "800"))
    RAG_CHUNK_OVERLAP = int(os.getenv("RAG_CHUNK_OVERLAP", "120"))

    # File Uploads
    UPLOAD_FOLDER = _resolve_path("UPLOAD_FOLDER", "uploads")
    MAX_CONTENT_LENGTH_MB = int(os.getenv("MAX_CONTENT_LENGTH_MB", "10"))
    MAX_CONTENT_LENGTH = MAX_CONTENT_LENGTH_MB * 1024 * 1024
    ALLOWED_EXTENSIONS = {
        ext.strip().lower()
        for ext in os.getenv("ALLOWED_EXTENSIONS", "pdf,docx,txt,md").split(",")
        if ext.strip()
    }

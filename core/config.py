import os
from pathlib import Path
from typing import List, Set
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import computed_field

BASE_DIR = Path(__file__).resolve().parent.parent

# Explicitly load .env into os.environ with override
load_dotenv(dotenv_path=str(BASE_DIR / ".env"), override=True)

def is_serverless_env() -> bool:
    return any([
        bool(os.environ.get("VERCEL")),
        bool(os.environ.get("VERCEL_ENV")),
        bool(os.environ.get("AWS_LAMBDA_FUNCTION_NAME")),
        bool(os.environ.get("LAMBDA_TASK_ROOT")),
        not os.access(str(BASE_DIR), os.W_OK)
    ])

def get_writable_dir(subfolder: str = "") -> Path:
    target = Path("/tmp/storage") / subfolder if is_serverless_env() else BASE_DIR / "storage" / subfolder
    try:
        os.makedirs(target, exist_ok=True)
        return target
    except Exception:
        fallback = Path("/tmp/storage") / subfolder
        try:
            os.makedirs(fallback, exist_ok=True)
        except Exception:
            pass
        return fallback

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # Project Information
    PROJECT_NAME: str = "NEXORA AI - Multimodal AI Companion"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = True
    ENVIRONMENT: str = "development"

    # Server Configuration
    BACKEND_HOST: str = "127.0.0.1"
    BACKEND_PORT: int = 8000
    FRONTEND_PORT: int = 8501
    BACKEND_API_URL: str = "http://127.0.0.1:8000/api/v1"

    # Database Configuration (Default to SQLite for zero-config cloud/serverless)
    MYSQL_HOST: str = "127.0.0.1"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "root"
    MYSQL_PASSWORD: str = ""
    MYSQL_DATABASE: str = "nexora_ai"
    DB_TYPE: str = "sqlite"

    # AI Model Settings (Google Gemini)
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"

    # Storage Paths (Guaranteed writable across serverless and local)
    STORAGE_DIR: str = str(get_writable_dir(""))
    UPLOAD_DIR: str = str(get_writable_dir("uploads"))
    GENERATED_DIR: str = str(get_writable_dir("generated"))
    CHROMA_DIR: str = str(get_writable_dir("chroma"))

    # Security & Guardrails
    SECRET_KEY: str = "nexora_ai_production_grade_jwt_secret_key_32_bytes_super_secure_2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    MAX_UPLOAD_SIZE_MB: int = 15
    ALLOWED_EXTENSIONS: Set[str] = {
        "pdf", "docx", "txt", "jpg", "jpeg", "png", "webp", "wav", "mp3", "ogg", "webm"
    }
    RATE_LIMIT_PER_MINUTE: int = 60
    CORS_ORIGINS: List[str] = [
        "http://localhost:8501",
        "http://127.0.0.1:8501",
        "http://localhost:8000",
        "http://127.0.0.1:8000"
    ]

    @computed_field
    @property
    def DATABASE_URL(self) -> str:
        """Dynamically builds MySQL URL or SQLite fallback based on DB_TYPE."""
        if self.DB_TYPE.lower() == "sqlite" or (is_serverless_env() and self.MYSQL_HOST in ("127.0.0.1", "localhost")):
            db_dir = get_writable_dir("")
            db_path = db_dir / "nexora.db"
            return f"sqlite:///{db_path}"
        return (
            f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}@"
            f"{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}?charset=utf8mb4"
        )

def get_settings() -> Settings:
    load_dotenv(dotenv_path=str(BASE_DIR / ".env"), override=True)
    return Settings()

settings = get_settings()

# Ensure directories exist safely
try:
    os.makedirs(settings.STORAGE_DIR, exist_ok=True)
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(settings.GENERATED_DIR, exist_ok=True)
    os.makedirs(settings.CHROMA_DIR, exist_ok=True)
except Exception:
    pass

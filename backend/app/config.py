from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
SAMPLE_DATA_DIR = ROOT_DIR / "sample_data"
DB_PATH = BACKEND_DIR / "chroma_colours2027_v3.db"
CHROMA_DIR = BACKEND_DIR / "chroma_data"


class Settings(BaseSettings):
    app_name: str = "CHROMA 2027"
    environment: str = "development"
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    faculty_diagnostics_pin: str = ""
    sync_interval_seconds: int = 60
    google_sheet_events_csv_url: str = ""
    google_sheet_id: str = ""
    chat_rate_limit_per_minute: int = 30  # per visitor address; protects the free AI quota

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        extra="ignore",
    )


settings = Settings()
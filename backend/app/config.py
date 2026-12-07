from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
SAMPLE_DATA_DIR = ROOT_DIR / "sample_data"
DB_PATH = BACKEND_DIR / "chroma_colours2027.db"
CHROMA_DIR = BACKEND_DIR / "chroma_data"


class Settings(BaseSettings):
    app_name: str = "CHROMA 2027"
    environment: str = "development"
    groq_api_key: str = ""
    faculty_diagnostics_pin: str = "dean2027"
    sync_interval_seconds: int = 60
    google_sheet_events_csv_url: str = ""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        extra="ignore",
    )


settings = Settings()
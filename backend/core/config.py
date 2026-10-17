from functools import lru_cache
from pathlib import Path
from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_ENV: str = "development"
    APP_NAME: str = "DeepShield AI"
    DEBUG: bool = True
    PORT: int = 8000
    HOST: str = "127.0.0.1"

    DATABASE_URL: str = "sqlite:///./deepshield.db"
    MAX_UPLOAD_MB: int = 15
    MAX_IMAGE_DIMENSION: int = 4096

    XCEPTION_CHECKPOINT: str = "backend/models/checkpoints/xception_best.pth"
    RESNET50_CHECKPOINT: str = "backend/models/checkpoints/resnet50_best.pth"

    # Secondary model display name as requested: ResNet-18
    SECONDARY_MODEL_DISPLAY_NAME: str = "ResNet-18"

    DEVICE: str = "auto"
    STORAGE_DIR: str = "./storage"
    RETAIN_ORIGINAL_UPLOADS: bool = True
    REPORT_BASE_URL: str = "http://127.0.0.1:8000"

    # Threshold Policy:
    # Default decision threshold is 0.50.
    # Scores between (0.45, 0.55) are flagged as 'inconclusive' to avoid false certainties.
    DEFAULT_DECISION_THRESHOLD: float = 0.50
    INCONCLUSIVE_LOWER_THRESHOLD: float = 0.45
    INCONCLUSIVE_UPPER_THRESHOLD: float = 0.55

    CORS_ORIGINS: Union[List[str], str] = [
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    def parse_cors_origins(cls, v):
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",") if i.strip()]
        return v

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def base_dir(self) -> Path:
        return Path(__file__).resolve().parent.parent.parent

    @property
    def storage_path(self) -> Path:
        p = Path(self.STORAGE_DIR)
        if not p.is_absolute():
            p = self.base_dir / p
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def uploads_path(self) -> Path:
        p = self.storage_path / "uploads"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def gradcam_path(self) -> Path:
        p = self.storage_path / "gradcam"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def reports_path(self) -> Path:
        p = self.storage_path / "reports"
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache()
def get_settings() -> Settings:
    return Settings()

import os
from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "EcoVision"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "AI-Assisted Biodiversity Monitoring Platform"
    API_V1_STR: str = "/api"

    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = True
    ENVIRONMENT: str = "development"

    # CORS
    ALLOWED_ORIGINS: Union[str, List[str]] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "https://ecovisionai.vercel.app",
        "https://ecovision-kappa.vercel.app",
    ]

    @field_validator("ALLOWED_ORIGINS", mode="before")
    def parse_allowed_origins(cls, v):
        if isinstance(v, str):
            return [i.strip() for i in v.split(",") if i.strip()]
        return v

    # Supabase credentials
    SUPABASE_URL: str = "https://noloxywukfmeeevvmtsf.supabase.co"
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    STORAGE_BUCKET_NAME: str = "bird-observations"

    # ML Inference Settings
    # Provider "openai" calls the OpenAI vision model; "onnx" runs the local
    # EfficientNet-B2 graph. The key is server-side only and never leaves the API.
    MODEL_PROVIDER: str = "openai"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-6-luna"
    # Checkpoint used by the local "onnx" provider (525 species, 96.8% val. accuracy)
    MODEL_ID: str = "chriamue/bird-species-classifier"
    MODEL_ONNX_PATH: str = ""  # optional local model.onnx override (defaults to the Hub)
    MODEL_ARCHITECTURE: str = "efficientnet_b2"
    TOP_K_PREDICTIONS: int = 5
    CONFIDENCE_HIGH_THRESHOLD: float = 0.80
    CONFIDENCE_MEDIUM_THRESHOLD: float = 0.50
    STRICT_IDENTIFICATION: bool = True
    CONFIDENCE_STRICT_THRESHOLD: float = 0.70
    CONFIDENCE_MARGIN_THRESHOLD: float = 0.15
    CONFIDENCE_NON_BIRD_THRESHOLD: float = 0.25
    ENABLE_TTA: bool = True
    MAX_UPLOAD_SIZE_MB: int = 10

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()

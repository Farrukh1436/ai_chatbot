from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env", extra="ignore"
    )

    database_url: str
    testdb_url: str
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int
    openrouter_api_key: str
    google_api_key: str
    openai_api_key: str
    ai_model: str
    embedding_model: str
    redis_url: str
    smtp_user: str
    smtp_password: str
    oauth_client_id: str
    oauth_client_secret: str

settings = Settings()

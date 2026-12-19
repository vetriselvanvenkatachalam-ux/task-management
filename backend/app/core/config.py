from pathlib import Path
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]

class Settings(BaseSettings):
    app_name: str = "Task Management API"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    secret_key: str = "development-only-change-me"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 14
    auth_cookie_secure: bool | None = None
    jwt_algorithm: str = "HS256"
    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3307
    mysql_database: str = "task_management"
    mysql_user: str = "task_app"
    mysql_password: str = "change-me"
    redis_url: str = "redis://localhost:6380/0"
    mongodb_url: str = "mongodb://localhost:27018"
    mongodb_database: str = "task_management"
    cors_origins: list[str] = ["http://localhost:5173"]
    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")

    @model_validator(mode="after")
    def validate_production_settings(self):
        if self.environment.lower() in {"production", "prod"}:
            if self.secret_key == "development-only-change-me" or len(self.secret_key) < 32:
                raise ValueError("Production SECRET_KEY must contain at least 32 non-default characters")
            if not self.cors_origins or any("localhost" in origin or "127.0.0.1" in origin for origin in self.cors_origins):
                raise ValueError("Production CORS_ORIGINS must contain explicit non-local origins")
        return self

settings = Settings()

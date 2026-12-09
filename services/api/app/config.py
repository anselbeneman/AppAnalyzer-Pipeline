from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    database_url: str = "sqlite+pysqlite:///./worker_system.db"
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"
    internal_api_secret: str = "dev-secret"
    auto_create_tables: bool = True
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @model_validator(mode="after")
    def validate_production_settings(self):
        if self.app_env.lower() == "production":
            if len(self.internal_api_secret) < 32 or self.internal_api_secret == "dev-secret":
                raise ValueError("INTERNAL_API_SECRET must be a unique secret of at least 32 characters in production")
            if self.auto_create_tables:
                raise ValueError("AUTO_CREATE_TABLES must be false in production; use Alembic migrations")
            if self.database_url.startswith("sqlite"):
                raise ValueError("Production DATABASE_URL must use PostgreSQL")
            if self.celery_broker_url.startswith("redis://"):
                raise ValueError("Production Celery broker must use TLS (rediss://)")
        return self


settings = Settings()

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Capability Service"
    app_env: str = "dev"
    log_level: str = "INFO"
    capability_provider: str = Field(default="auto")
    siliconflow_api_key: str | None = None
    siliconflow_model: str = "Pro/zai-org/GLM-5"
    siliconflow_base_url: str = "https://api.siliconflow.cn/v1"
    request_timeout_seconds: float = 60.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()

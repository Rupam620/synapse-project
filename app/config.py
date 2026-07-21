from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str = "sqlite:///./swiggy_demo.db"
    JWT_SECRET_KEY: str = "dev-insecure-default"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

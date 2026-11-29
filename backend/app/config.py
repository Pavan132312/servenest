from functools import lru_cache

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    app_origin: str = "http://localhost:5173"
    app_secret_key: SecretStr
    database_url: SecretStr
    cookie_secure: bool = False
    session_hours: int = 12
    trusted_hosts: str = "localhost,127.0.0.1,testserver"

    @field_validator("session_hours")
    @classmethod
    def session_duration_is_bounded(cls, value: int) -> int:
        if not 1 <= value <= 24:
            raise ValueError("SESSION_HOURS must be between 1 and 24")
        return value

    @model_validator(mode="after")
    def validate_security_settings(self):
        if len(self.app_secret_key.get_secret_value()) < 32:
            raise ValueError("APP_SECRET_KEY must contain at least 32 characters")
        if self.app_env == "production" and not self.cookie_secure:
            raise ValueError("COOKIE_SECURE must be true in production")
        return self

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def allowed_hosts(self) -> list[str]:
        return [host.strip() for host in self.trusted_hosts.split(",") if host.strip()]

    @property
    def sqlalchemy_database_url(self) -> str:
        """Use the installed pure-Python MySQL driver for generic mysql:// URLs."""
        url = make_url(self.database_url.get_secret_value())
        if url.drivername == "mysql":
            url = url.set(drivername="mysql+pymysql")
        return url.render_as_string(hide_password=False)


@lru_cache
def get_settings() -> Settings:
    return Settings()

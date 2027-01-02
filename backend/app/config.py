from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
APP_ROLE = "forensics_app"


class Settings(BaseSettings):
    """Application settings, read from environment variables or the .env file."""

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    postgres_user: str
    postgres_password: str
    postgres_db: str
    app_db_password: str
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5433
    custody_signing_key: str = ""

    @property
    def database_url(self) -> str:
        """Owner connection. Used by migrations and admin work only."""
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def app_database_url(self) -> str:
        """Address for the running API: the restricted role, not the owner."""
        return (
            f"postgresql+psycopg://{APP_ROLE}:{self.app_db_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

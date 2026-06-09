"""Application configuration loaded from environment variables."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """MetaTrader 5 and trading defaults."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        env_ignore_empty=True,
    )

    mt5_terminal_path: str | None = Field(default=None, alias="MT5_TERMINAL_PATH")
    mt5_login: int | None = Field(default=None, alias="MT5_LOGIN")
    mt5_password: str | None = Field(default=None, alias="MT5_PASSWORD")
    mt5_server: str | None = Field(default=None, alias="MT5_SERVER")
    mt5_timeout_ms: int = Field(default=60_000, alias="MT5_TIMEOUT_MS")

    default_symbol: str = Field(default="EURUSD", alias="DEFAULT_SYMBOL")
    default_lot: float = Field(default=0.01, alias="DEFAULT_LOT")
    default_deviation: int = Field(default=20, alias="DEFAULT_DEVIATION")
    default_magic: int = Field(default=20260609, alias="DEFAULT_MAGIC")

    @property
    def has_credentials(self) -> bool:
        return self.mt5_login is not None and self.mt5_password is not None


def get_settings(env_file: str | Path | None = None) -> Settings:
    if env_file is None:
        return Settings()
    return Settings(_env_file=str(env_file))

"""Tests for configuration loading."""

from molk_trading.config import Settings


def test_default_settings() -> None:
    settings = Settings(
        _env_file=None,
        MT5_LOGIN=None,
        MT5_PASSWORD=None,
    )
    assert settings.default_symbol == "EURUSD"
    assert settings.default_lot == 0.01
    assert settings.has_credentials is False


def test_credentials_detected() -> None:
    settings = Settings(
        _env_file=None,
        MT5_LOGIN=12345,
        MT5_PASSWORD="secret",
    )
    assert settings.has_credentials is True

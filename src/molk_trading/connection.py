"""MetaTrader 5 terminal connection lifecycle."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING, Any, Generator

from molk_trading.config import Settings, get_settings
from molk_trading.mt5_import import get_mt5
from molk_trading.exceptions import MT5ConnectionError, MT5OperationError

if TYPE_CHECKING:
    from types import TracebackType


class MT5Client:
    """Manages connection to a local MetaTrader 5 terminal."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._connected = False

    def connect(self) -> None:
        if self._connected:
            return

        kwargs: dict[str, Any] = {"timeout": self.settings.mt5_timeout_ms}
        if self.settings.mt5_terminal_path:
            kwargs["path"] = self.settings.mt5_terminal_path
        if self.settings.has_credentials:
            kwargs["login"] = self.settings.mt5_login
            kwargs["password"] = self.settings.mt5_password
            if self.settings.mt5_server:
                kwargs["server"] = self.settings.mt5_server

        mt5 = get_mt5()
        if not mt5.initialize(**kwargs):
            error = mt5.last_error()
            raise MT5ConnectionError(f"Failed to initialize MT5: {error}", error_code=error)

        self._connected = True

    def disconnect(self) -> None:
        if self._connected:
            get_mt5().shutdown()
            self._connected = False

    def ensure_connected(self) -> None:
        if not self._connected:
            self.connect()

    def terminal_info(self) -> Any:
        self.ensure_connected()
        mt5 = get_mt5()
        info = mt5.terminal_info()
        if info is None:
            raise MT5OperationError("terminal_info() returned None", mt5.last_error())
        return info

    def account_info(self) -> Any:
        self.ensure_connected()
        mt5 = get_mt5()
        info = mt5.account_info()
        if info is None:
            raise MT5OperationError("account_info() returned None", mt5.last_error())
        return info

    def version(self) -> tuple[int, int, str]:
        self.ensure_connected()
        mt5 = get_mt5()
        version = mt5.version()
        if version is None:
            raise MT5OperationError("version() returned None", mt5.last_error())
        return version

    def __enter__(self) -> MT5Client:
        self.connect()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self.disconnect()


@contextmanager
def mt5_session(settings: Settings | None = None) -> Generator[MT5Client, None, None]:
    """Context manager that connects and disconnects from MT5."""
    client = MT5Client(settings)
    try:
        client.connect()
        yield client
    finally:
        client.disconnect()

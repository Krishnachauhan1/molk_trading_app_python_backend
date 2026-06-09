"""Custom exceptions for the trading platform."""


class TradingPlatformError(Exception):
    """Base exception for all platform errors."""


class MT5ConnectionError(TradingPlatformError):
    """Raised when MetaTrader 5 connection fails."""

    def __init__(self, message: str, error_code: tuple[int, str] | None = None):
        super().__init__(message)
        self.error_code = error_code


class MT5OperationError(TradingPlatformError):
    """Raised when an MT5 API call fails."""

    def __init__(self, message: str, error_code: tuple[int, str] | None = None):
        super().__init__(message)
        self.error_code = error_code


class OrderValidationError(TradingPlatformError):
    """Raised when order_check rejects a trade request."""


class SymbolNotFoundError(TradingPlatformError):
    """Raised when a symbol is unavailable on the connected account."""

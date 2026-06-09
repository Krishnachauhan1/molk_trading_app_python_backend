"""Market data retrieval from MetaTrader 5."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd

from molk_trading.connection import MT5Client
from molk_trading.mt5_import import get_mt5
from molk_trading.exceptions import MT5OperationError, SymbolNotFoundError


class MarketDataService:
    """Fetch symbols, ticks, and OHLCV bars from MT5."""

    def __init__(self, client: MT5Client) -> None:
        self.client = client

    def _ensure_symbol(self, symbol: str) -> Any:
        self.client.ensure_connected()
        mt5 = get_mt5()
        if not mt5.symbol_select(symbol, True):
            raise SymbolNotFoundError(f"Symbol not available: {symbol}")
        info = mt5.symbol_info(symbol)
        if info is None:
            raise SymbolNotFoundError(f"Symbol not found: {symbol}")
        return info

    def get_symbol_info(self, symbol: str) -> Any:
        return self._ensure_symbol(symbol)

    def get_tick(self, symbol: str) -> Any:
        self._ensure_symbol(symbol)
        mt5 = get_mt5()
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            raise MT5OperationError(f"Failed to get tick for {symbol}", mt5.last_error())
        return tick

    def get_bars(
        self,
        symbol: str,
        timeframe: int,
        count: int,
        start: datetime | None = None,
    ) -> pd.DataFrame:
        self._ensure_symbol(symbol)
        mt5 = get_mt5()

        if start is not None:
            rates = mt5.copy_rates_from(symbol, timeframe, start, count)
        else:
            rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, count)

        if rates is None or len(rates) == 0:
            raise MT5OperationError(
                f"Failed to fetch bars for {symbol}",
                mt5.last_error(),
            )

        df = pd.DataFrame(rates)
        df["time"] = pd.to_datetime(df["time"], unit="s", utc=True)
        return df

    def get_bars_range(
        self,
        symbol: str,
        timeframe: int,
        date_from: datetime,
        date_to: datetime,
    ) -> pd.DataFrame:
        self._ensure_symbol(symbol)
        mt5 = get_mt5()
        rates = mt5.copy_rates_range(symbol, timeframe, date_from, date_to)

        if rates is None or len(rates) == 0:
            raise MT5OperationError(
                f"Failed to fetch bar range for {symbol}",
                mt5.last_error(),
            )

        df = pd.DataFrame(rates)
        df["time"] = pd.to_datetime(df["time"], unit="s", utc=True)
        return df

    def list_symbols(self, group: str = "*") -> list[str]:
        self.client.ensure_connected()
        mt5 = get_mt5()
        symbols = mt5.symbols_get(group)
        if symbols is None:
            raise MT5OperationError("symbols_get() failed", mt5.last_error())
        return [s.name for s in symbols]

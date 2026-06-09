"""Base strategy framework for automated trading."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal

import pandas as pd

from molk_trading.config import Settings, get_settings
from molk_trading.constants import TIMEFRAME_H1
from molk_trading.connection import MT5Client
from molk_trading.market_data import MarketDataService
from molk_trading.orders import OrderService, TradeRequest

logger = logging.getLogger(__name__)

Signal = Literal["buy", "sell", "hold"]


@dataclass
class StrategyContext:
    client: MT5Client
    market_data: MarketDataService
    orders: OrderService
    settings: Settings


class BaseStrategy(ABC):
    """Subclass to implement signal logic and optional trade execution."""

    def __init__(
        self,
        symbol: str,
        timeframe: int = TIMEFRAME_H1,
        settings: Settings | None = None,
    ) -> None:
        self.symbol = symbol
        self.timeframe = timeframe
        self.settings = settings or get_settings()

    @abstractmethod
    def generate_signal(self, bars: pd.DataFrame) -> Signal:
        """Return buy, sell, or hold based on market data."""

    def on_tick(self, ctx: StrategyContext) -> Signal:
        bars = ctx.market_data.get_bars(self.symbol, self.timeframe, count=200)
        return self.generate_signal(bars)

    def execute(self, ctx: StrategyContext, signal: Signal) -> None:
        if signal == "hold":
            return

        positions = ctx.orders.get_positions(self.symbol)
        if positions:
            logger.info("Position already open for %s — skipping", self.symbol)
            return

        trade = TradeRequest(
            symbol=self.symbol,
            side=signal,
            volume=self.settings.default_lot,
        )
        result = ctx.orders.send_order(trade)
        logger.info("Order executed: ticket=%s", result.order)


class MovingAverageCrossStrategy(BaseStrategy):
    """Simple SMA crossover: fast crosses above slow → buy, below → sell."""

    def __init__(
        self,
        symbol: str,
        fast_period: int = 10,
        slow_period: int = 30,
        timeframe: int = TIMEFRAME_H1,
        settings: Settings | None = None,
    ) -> None:
        super().__init__(symbol, timeframe, settings)
        self.fast_period = fast_period
        self.slow_period = slow_period

    def generate_signal(self, bars: pd.DataFrame) -> Signal:
        if len(bars) < self.slow_period + 2:
            return "hold"

        close = bars["close"]
        fast = close.rolling(self.fast_period).mean()
        slow = close.rolling(self.slow_period).mean()

        prev_fast, curr_fast = fast.iloc[-2], fast.iloc[-1]
        prev_slow, curr_slow = slow.iloc[-2], slow.iloc[-1]

        if prev_fast <= prev_slow and curr_fast > curr_slow:
            return "buy"
        if prev_fast >= prev_slow and curr_fast < curr_slow:
            return "sell"
        return "hold"

"""Fetch and display recent OHLCV bars for a symbol."""

from molk_trading.connection import MT5Client
from molk_trading.constants import TIMEFRAME_H1
from molk_trading.config import get_settings
from molk_trading.market_data import MarketDataService


def main() -> None:
    settings = get_settings()
    symbol = settings.default_symbol

    with MT5Client(settings) as client:
        data = MarketDataService(client)
        tick = data.get_tick(symbol)
        bars = data.get_bars(symbol, TIMEFRAME_H1, count=5)

        print(f"Latest tick for {symbol}:")
        print(f"  Bid: {tick.bid}  Ask: {tick.ask}  Spread: {tick.ask - tick.bid:.5f}")
        print()
        print(f"Last 5 H1 bars for {symbol}:")
        print(bars[["time", "open", "high", "low", "close", "tick_volume"]].to_string(index=False))


if __name__ == "__main__":
    main()

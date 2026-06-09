"""Run the SMA crossover strategy in analysis-only mode (no orders)."""

from molk_trading.config import get_settings
from molk_trading.connection import MT5Client
from molk_trading.market_data import MarketDataService
from molk_trading.orders import OrderService
from molk_trading.strategy import MovingAverageCrossStrategy, StrategyContext


def main() -> None:
    settings = get_settings()
    strategy = MovingAverageCrossStrategy(symbol=settings.default_symbol)

    with MT5Client(settings) as client:
        market_data = MarketDataService(client)
        order_service = OrderService(client, market_data, settings)
        ctx = StrategyContext(
            client=client,
            market_data=market_data,
            orders=order_service,
            settings=settings,
        )

        signal = strategy.on_tick(ctx)
        print(f"Strategy signal for {strategy.symbol}: {signal}")

        positions = order_service.get_positions(strategy.symbol)
        print(f"Open positions: {len(positions)}")


if __name__ == "__main__":
    main()

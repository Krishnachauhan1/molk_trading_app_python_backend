"""Command-line interface for the trading platform."""

from __future__ import annotations

import argparse
import logging
import sys

from molk_trading.config import get_settings
from molk_trading.constants import TIMEFRAME_H1, TIMEFRAMES
from molk_trading.connection import MT5Client
from molk_trading.market_data import MarketDataService
from molk_trading.orders import OrderService
from molk_trading.strategy import MovingAverageCrossStrategy, StrategyContext


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def cmd_status(_: argparse.Namespace) -> int:
    settings = get_settings()
    with MT5Client(settings) as client:
        terminal = client.terminal_info()
        account = client.account_info()
        version = client.version()

        print(f"MT5 version: {version[0]}.{version[1]} ({version[2]})")
        print(f"Terminal: {terminal.name} — connected={terminal.connected}")
        print(f"Account: {account.login} | Balance: {account.balance} {account.currency}")
        print(f"Server: {account.server} | Leverage: 1:{account.leverage}")
    return 0


def cmd_bars(args: argparse.Namespace) -> int:
    settings = get_settings()
    timeframe = TIMEFRAMES.get(args.timeframe.upper(), TIMEFRAME_H1)

    with MT5Client(settings) as client:
        data = MarketDataService(client)
        df = data.get_bars(args.symbol, timeframe, count=args.count)
        print(df.tail(args.count).to_string(index=False))
    return 0


def cmd_positions(args: argparse.Namespace) -> int:
    settings = get_settings()
    with MT5Client(settings) as client:
        orders = OrderService(client, MarketDataService(client), settings)
        positions = orders.get_positions(args.symbol)

        if not positions:
            print("No open positions.")
            return 0

        for pos in positions:
            print(
                f"#{pos.ticket} {pos.symbol} "
                f"{'BUY' if pos.type == 0 else 'SELL'} "
                f"vol={pos.volume} profit={pos.profit}"
            )
    return 0


def cmd_run_strategy(args: argparse.Namespace) -> int:
    settings = get_settings()
    strategy = MovingAverageCrossStrategy(
        symbol=args.symbol,
        fast_period=args.fast,
        slow_period=args.slow,
    )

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
        print(f"Signal: {signal}")

        if args.execute and signal != "hold":
            strategy.execute(ctx, signal)
            print("Trade executed.")
        elif args.execute:
            print("No trade — hold signal.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="molk-trading",
        description="MetaTrader 5 trading platform CLI",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable debug logging")
    sub = parser.add_subparsers(dest="command", required=True)

    status = sub.add_parser("status", help="Show terminal and account info")
    status.set_defaults(func=cmd_status)

    bars = sub.add_parser("bars", help="Fetch recent OHLCV bars")
    bars.add_argument("symbol", nargs="?", default="EURUSD")
    bars.add_argument("--timeframe", default="H1", help="M1, M5, M15, H1, H4, D1, ...")
    bars.add_argument("--count", type=int, default=10)
    bars.set_defaults(func=cmd_bars)

    positions = sub.add_parser("positions", help="List open positions")
    positions.add_argument("symbol", nargs="?", default=None)
    positions.set_defaults(func=cmd_positions)

    run = sub.add_parser("run", help="Run SMA crossover strategy once")
    run.add_argument("symbol", nargs="?", default="EURUSD")
    run.add_argument("--fast", type=int, default=10)
    run.add_argument("--slow", type=int, default=30)
    run.add_argument(
        "--execute",
        action="store_true",
        help="Send orders when signal is buy/sell (use demo account first)",
    )
    run.set_defaults(func=cmd_run_strategy)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    _setup_logging(args.verbose)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

"""Order and position management via MetaTrader 5."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from molk_trading.config import Settings, get_settings
from molk_trading.mt5_import import get_mt5
from molk_trading.connection import MT5Client
from molk_trading.exceptions import MT5OperationError, OrderValidationError
from molk_trading.market_data import MarketDataService

OrderSide = Literal["buy", "sell"]


@dataclass
class TradeRequest:
    symbol: str
    side: OrderSide
    volume: float
    sl: float | None = None
    tp: float | None = None
    deviation: int | None = None
    magic: int | None = None
    comment: str = "molk-trading"


class OrderService:
    """Validate and execute trades through MT5."""

    def __init__(
        self,
        client: MT5Client,
        market_data: MarketDataService,
        settings: Settings | None = None,
    ) -> None:
        self.client = client
        self.market_data = market_data
        self.settings = settings or get_settings()

    def _build_request(self, trade: TradeRequest) -> dict[str, Any]:
        mt5 = get_mt5()
        symbol_info = self.market_data.get_symbol_info(trade.symbol)
        tick = self.market_data.get_tick(trade.symbol)

        order_type = mt5.ORDER_TYPE_BUY if trade.side == "buy" else mt5.ORDER_TYPE_SELL
        price = tick.ask if trade.side == "buy" else tick.bid

        request: dict[str, Any] = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": trade.symbol,
            "volume": trade.volume,
            "type": order_type,
            "price": price,
            "deviation": trade.deviation or self.settings.default_deviation,
            "magic": trade.magic or self.settings.default_magic,
            "comment": trade.comment,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": self._filling_mode(symbol_info),
        }

        if trade.sl is not None:
            request["sl"] = trade.sl
        if trade.tp is not None:
            request["tp"] = trade.tp

        return request

    @staticmethod
    def _filling_mode(symbol_info: Any) -> int:
        mt5 = get_mt5()
        filling = symbol_info.filling_mode
        if filling & mt5.SYMBOL_FILLING_FOK:
            return mt5.ORDER_FILLING_FOK
        if filling & mt5.SYMBOL_FILLING_IOC:
            return mt5.ORDER_FILLING_IOC
        return mt5.ORDER_FILLING_RETURN

    def check_order(self, trade: TradeRequest) -> Any:
        self.client.ensure_connected()
        mt5 = get_mt5()
        request = self._build_request(trade)
        result = mt5.order_check(request)
        if result is None:
            raise MT5OperationError("order_check() failed", mt5.last_error())
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            raise OrderValidationError(
                f"Order rejected: {result.comment} (retcode={result.retcode})"
            )
        return result

    def send_order(self, trade: TradeRequest, *, validate: bool = True) -> Any:
        self.client.ensure_connected()
        mt5 = get_mt5()
        request = self._build_request(trade)

        if validate:
            check = mt5.order_check(request)
            if check is None:
                raise MT5OperationError("order_check() failed", mt5.last_error())
            if check.retcode != mt5.TRADE_RETCODE_DONE:
                raise OrderValidationError(
                    f"Order rejected: {check.comment} (retcode={check.retcode})"
                )

        result = mt5.order_send(request)
        if result is None:
            raise MT5OperationError("order_send() failed", mt5.last_error())
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            raise MT5OperationError(
                f"Order failed: {result.comment} (retcode={result.retcode})"
            )
        return result

    def get_positions(self, symbol: str | None = None) -> list[Any]:
        self.client.ensure_connected()
        mt5 = get_mt5()
        if symbol:
            positions = mt5.positions_get(symbol=symbol)
        else:
            positions = mt5.positions_get()

        if positions is None:
            error = mt5.last_error()
            if error[0] == 1:  # no positions
                return []
            raise MT5OperationError("positions_get() failed", error)
        return list(positions)

    def close_position(self, ticket: int, deviation: int | None = None) -> Any:
        self.client.ensure_connected()
        mt5 = get_mt5()
        positions = mt5.positions_get(ticket=ticket)
        if not positions:
            raise MT5OperationError(f"Position {ticket} not found", mt5.last_error())

        position = positions[0]
        tick = self.market_data.get_tick(position.symbol)

        if position.type == mt5.POSITION_TYPE_BUY:
            order_type = mt5.ORDER_TYPE_SELL
            price = tick.bid
        else:
            order_type = mt5.ORDER_TYPE_BUY
            price = tick.ask

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": position.symbol,
            "volume": position.volume,
            "type": order_type,
            "position": ticket,
            "price": price,
            "deviation": deviation or self.settings.default_deviation,
            "magic": position.magic,
            "comment": "molk-trading close",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }

        result = mt5.order_send(request)
        if result is None:
            raise MT5OperationError("order_send() failed", mt5.last_error())
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            raise MT5OperationError(
                f"Close failed: {result.comment} (retcode={result.retcode})"
            )
        return result

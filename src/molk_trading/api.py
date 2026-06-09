"""REST API for the Flutter trading UI."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Any, Generator

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from molk_trading.config import get_settings
from molk_trading.connection import MT5Client
from molk_trading.constants import TIMEFRAMES, TIMEFRAME_H1
from molk_trading.market_data import MarketDataService
from molk_trading.orders import OrderService, TradeRequest
from molk_trading.platform import mt5_unavailable_reason
from molk_trading.strategy import MovingAverageCrossStrategy, StrategyContext

app = FastAPI(title="Molk Trading API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class HealthResponse(BaseModel):
    status: str
    demo_mode: bool
    message: str | None = None


class AccountResponse(BaseModel):
    login: int
    balance: float
    equity: float
    currency: str
    server: str
    leverage: int
    demo_mode: bool = False


class StatusResponse(BaseModel):
    connected: bool
    terminal_name: str
    mt5_version: str
    account: AccountResponse
    demo_mode: bool = False


class BarResponse(BaseModel):
    time: str
    open: float
    high: float
    low: float
    close: float
    volume: int


class TickResponse(BaseModel):
    symbol: str
    bid: float
    ask: float
    spread: float


class PositionResponse(BaseModel):
    ticket: int
    symbol: str
    side: str
    volume: float
    profit: float
    price_open: float


class StrategyRunRequest(BaseModel):
    symbol: str = "EURUSD"
    fast_period: int = Field(default=10, ge=2)
    slow_period: int = Field(default=30, ge=3)
    execute: bool = False


class StrategyRunResponse(BaseModel):
    symbol: str
    signal: str
    executed: bool
    demo_mode: bool = False


def _demo_account() -> AccountResponse:
    return AccountResponse(
        login=10000001,
        balance=10_000.0,
        equity=10_245.50,
        currency="USD",
        server="Demo-Server",
        leverage=100,
        demo_mode=True,
    )


def _demo_bars(symbol: str, count: int) -> list[BarResponse]:
    base = 1.0850 if "EUR" in symbol else 1.2650
    now = datetime.now(timezone.utc)
    bars: list[BarResponse] = []
    price = base
    for i in range(count):
        delta = (count - i) * 0.0003
        o = price
        h = o + 0.0008
        l = o - 0.0006
        c = o + delta
        bars.append(
            BarResponse(
                time=(now - timedelta(hours=count - i)).isoformat(),
                open=round(o, 5),
                high=round(h, 5),
                low=round(l, 5),
                close=round(c, 5),
                volume=120 + i * 3,
            )
        )
        price = c
    return bars


def _demo_positions() -> list[PositionResponse]:
    return [
        PositionResponse(
            ticket=1001,
            symbol="EURUSD",
            side="buy",
            volume=0.10,
            profit=24.50,
            price_open=1.0820,
        ),
        PositionResponse(
            ticket=1002,
            symbol="GBPUSD",
            side="sell",
            volume=0.05,
            profit=-8.30,
            price_open=1.2680,
        ),
    ]


@contextmanager
def _mt5_services() -> Generator[tuple[MT5Client, MarketDataService, OrderService], None, None]:
    client = MT5Client(get_settings())
    client.connect()
    try:
        market = MarketDataService(client)
        orders = OrderService(client, market, get_settings())
        yield client, market, orders
    finally:
        client.disconnect()


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    reason = mt5_unavailable_reason()
    if reason:
        return HealthResponse(status="ok", demo_mode=True, message=reason)
    return HealthResponse(status="ok", demo_mode=False)


@app.get("/status", response_model=StatusResponse)
def status() -> StatusResponse:
    reason = mt5_unavailable_reason()
    if reason:
        account = _demo_account()
        return StatusResponse(
            connected=False,
            terminal_name="Demo (no MT5)",
            mt5_version="n/a",
            account=account,
            demo_mode=True,
        )

    with _mt5_services() as (client, _, _):
        terminal = client.terminal_info()
        account = client.account_info()
        version = client.version()
        return StatusResponse(
            connected=bool(terminal.connected),
            terminal_name=terminal.name,
            mt5_version=f"{version[0]}.{version[1]}",
            account=AccountResponse(
                login=account.login,
                balance=account.balance,
                equity=account.equity,
                currency=account.currency,
                server=account.server,
                leverage=account.leverage,
            ),
        )


@app.get("/tick/{symbol}", response_model=TickResponse)
def tick(symbol: str) -> TickResponse:
    symbol = symbol.upper()
    if mt5_unavailable_reason():
        base = 1.0850 if "EUR" in symbol else 1.2650
        return TickResponse(symbol=symbol, bid=base, ask=base + 0.00015, spread=0.00015)

    with _mt5_services() as (client, market, _):
        t = market.get_tick(symbol)
        return TickResponse(symbol=symbol, bid=t.bid, ask=t.ask, spread=round(t.ask - t.bid, 5))


@app.get("/bars", response_model=list[BarResponse])
def bars(
    symbol: str = Query(default="EURUSD"),
    timeframe: str = Query(default="H1"),
    count: int = Query(default=50, ge=1, le=500),
) -> list[BarResponse]:
    symbol = symbol.upper()
    tf = TIMEFRAMES.get(timeframe.upper(), TIMEFRAME_H1)

    if mt5_unavailable_reason():
        return _demo_bars(symbol, count)

    with _mt5_services() as (client, market, _):
        df = market.get_bars(symbol, tf, count=count)
        return [
            BarResponse(
                time=row["time"].isoformat(),
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=int(row["tick_volume"]),
            )
            for _, row in df.iterrows()
        ]


@app.get("/positions", response_model=list[PositionResponse])
def positions(symbol: str | None = None) -> list[PositionResponse]:
    if mt5_unavailable_reason():
        items = _demo_positions()
        if symbol:
            items = [p for p in items if p.symbol == symbol.upper()]
        return items

    with _mt5_services() as (client, market, orders):
        raw = orders.get_positions(symbol.upper() if symbol else None)
        return [
            PositionResponse(
                ticket=p.ticket,
                symbol=p.symbol,
                side="buy" if p.type == 0 else "sell",
                volume=p.volume,
                profit=p.profit,
                price_open=p.price_open,
            )
            for p in raw
        ]


@app.post("/strategy/run", response_model=StrategyRunResponse)
def run_strategy(body: StrategyRunRequest) -> StrategyRunResponse:
    if mt5_unavailable_reason():
        return StrategyRunResponse(
            symbol=body.symbol.upper(),
            signal="hold",
            executed=False,
            demo_mode=True,
        )

    strategy = MovingAverageCrossStrategy(
        symbol=body.symbol.upper(),
        fast_period=body.fast_period,
        slow_period=body.slow_period,
    )
    with _mt5_services() as (client, market, order_service):
        ctx = StrategyContext(
            client=client,
            market_data=market,
            orders=order_service,
            settings=get_settings(),
        )
        signal = strategy.on_tick(ctx)
        executed = False
        if body.execute and signal != "hold":
            strategy.execute(ctx, signal)
            executed = True
        return StrategyRunResponse(
            symbol=body.symbol.upper(),
            signal=signal,
            executed=executed,
        )


@app.post("/orders")
def place_order(body: TradeRequest) -> dict[str, Any]:
    if mt5_unavailable_reason():
        raise HTTPException(status_code=503, detail="MT5 not available — cannot place orders in demo mode")

    with _mt5_services() as (client, market, orders):
        result = orders.send_order(body)
        return {"ticket": result.order, "retcode": result.retcode, "comment": result.comment}


def main() -> None:
    import uvicorn

    uvicorn.run("molk_trading.api:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    main()

# Molk Trading Platform (MetaTrader 5)

Python trading platform that connects to a local **MetaTrader 5** terminal for market data, order management, and automated strategies.

## Requirements

| Requirement | Notes |
|-------------|-------|
| **Windows** | The official `MetaTrader5` package only runs on Windows |
| **MetaTrader 5** | Installed and logged into a broker account (demo recommended) |
| **Python 3.10+** | 64-bit Python required |

> On macOS/Linux you can develop and run unit tests, but live MT5 connection requires a Windows machine or VM with MT5 running.

## Quick Start

### 1. Set up the environment

You are already in the project folder if you cloned into `molk_trading_platform_python`. Do **not** run `cd molk_trading_platform_python` again inside that folder.

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

**Windows:**

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

> On macOS, use `python3` if `python` is not found. After activating the venv, `python` and `pip` will work.

### 2. Configure credentials (optional)

Copy the example env file (run this as a single line — no comment on the same line):

```bash
cp .env.example .env
```

Then edit `.env` and fill in your MT5 details:

```env
MT5_TERMINAL_PATH=C:\Program Files\MetaTrader 5\terminal64.exe
MT5_LOGIN=12345678
MT5_PASSWORD=your_password
MT5_SERVER=YourBroker-Demo
DEFAULT_SYMBOL=EURUSD
```

If MT5 is already running and logged in, you can leave credentials empty — the platform attaches to the active terminal.

### 3. Verify connection (Windows only — requires MT5 terminal)

```bash
python examples/check_connection.py
molk-trading status
```

On macOS this step will fail because MetaTrader 5 only runs on Windows. Use `pytest` locally instead to verify the install.

### 4. Fetch market data

```bash
python examples/fetch_market_data.py
molk-trading bars EURUSD --timeframe H1 --count 20
```

### 5. Run a strategy (analysis only)

```bash
python examples/run_strategy.py
molk-trading run EURUSD --fast 10 --slow 30
```

To actually place orders (use a **demo account** first):

```bash
molk-trading run EURUSD --execute
```

## Project Structure

```
src/molk_trading/
├── config.py        # Settings from .env
├── connection.py    # MT5 connect / disconnect
├── market_data.py   # Bars, ticks, symbols
├── orders.py        # Order validation & execution
├── strategy.py      # Base strategy + SMA crossover example
└── cli.py           # Command-line interface

examples/            # Standalone scripts
tests/               # Unit tests (no MT5 required)
```

## Architecture

```mermaid
flowchart LR
    CLI[CLI / Scripts] --> Strategy[Strategy Layer]
    Strategy --> Orders[OrderService]
    Strategy --> Data[MarketDataService]
    Orders --> Client[MT5Client]
    Data --> Client
    Client --> MT5[MetaTrader 5 Terminal]
```

## Building Your Own Strategy

Subclass `BaseStrategy` and implement `generate_signal()`:

```python
from molk_trading.strategy import BaseStrategy, StrategyContext
import pandas as pd

class MyStrategy(BaseStrategy):
    def generate_signal(self, bars: pd.DataFrame) -> str:
        # return "buy", "sell", or "hold"
        ...
```

Wire it up with the provided services:

```python
from molk_trading.connection import MT5Client
from molk_trading.market_data import MarketDataService
from molk_trading.orders import OrderService
from molk_trading.strategy import StrategyContext

with MT5Client() as client:
    ctx = StrategyContext(
        client=client,
        market_data=MarketDataService(client),
        orders=OrderService(client, MarketDataService(client)),
        settings=get_settings(),
    )
    strategy = MyStrategy("EURUSD")
    signal = strategy.on_tick(ctx)
```

## Safety Notes

- Always test on a **demo account** before live trading.
- The platform calls `order_check()` before `order_send()` by default.
- Use `--execute` / `send_order()` only when you understand the risk.
- MT5 must stay running while your scripts execute.

## Development

```bash
# Run tests (no MT5 connection needed)
pytest

# Lint
ruff check src tests
```

## References

- [MetaTrader 5 Python API docs](https://www.mql5.com/en/docs/integration/python_metatrader5)
- [MetaTrader5 PyPI package](https://pypi.org/project/MetaTrader5/)

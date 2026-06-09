"""Verify MetaTrader 5 connection and print account summary."""

from molk_trading.connection import MT5Client
from molk_trading.config import get_settings


def main() -> None:
    settings = get_settings()

    with MT5Client(settings) as client:
        terminal = client.terminal_info()
        account = client.account_info()
        version = client.version()

        print("Connection successful!")
        print(f"  MT5 version : {version}")
        print(f"  Terminal    : {terminal.name}")
        print(f"  Connected   : {terminal.connected}")
        print(f"  Account     : {account.login}")
        print(f"  Balance     : {account.balance} {account.currency}")
        print(f"  Equity      : {account.equity} {account.currency}")
        print(f"  Server      : {account.server}")


if __name__ == "__main__":
    main()

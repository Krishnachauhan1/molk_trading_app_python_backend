"""Lazy MetaTrader5 import — only required at runtime on Windows."""

from __future__ import annotations

from typing import Any


def get_mt5() -> Any:
    try:
        import MetaTrader5 as mt5
    except ImportError as exc:
        raise ImportError(
            "MetaTrader5 is required but not installed. "
            "Install on Windows with: pip install MetaTrader5"
        ) from exc
    return mt5

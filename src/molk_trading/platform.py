"""Platform detection for MetaTrader 5 availability."""

from __future__ import annotations

import sys


def is_windows() -> bool:
    return sys.platform == "win32"


def mt5_unavailable_reason() -> str | None:
    """Return a user-facing reason if MT5 cannot run on this machine, else None."""
    if not is_windows():
        return (
            "MetaTrader 5 only runs on Windows. "
            "You are on macOS — use a Windows PC or VM with MT5 installed to connect."
        )
    try:
        import MetaTrader5  # noqa: F401
    except ImportError:
        return (
            "MetaTrader5 package is not installed. "
            "Run: pip install MetaTrader5"
        )
    return None

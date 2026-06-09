"""API tests (demo mode on non-Windows)."""

from fastapi.testclient import TestClient

from molk_trading.api import app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


def test_status_demo() -> None:
    response = client.get("/status")
    assert response.status_code == 200
    data = response.json()
    assert "account" in data
    assert data["account"]["balance"] > 0


def test_bars() -> None:
    response = client.get("/bars", params={"symbol": "EURUSD", "count": 10})
    assert response.status_code == 200
    bars = response.json()
    assert len(bars) == 10
    assert "close" in bars[0]

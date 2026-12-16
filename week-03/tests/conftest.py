import socket
from unittest.mock import MagicMock

import pytest

from loader import main


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Fail any test that tries to open a real network connection.

    `responses` already intercepts calls made through `requests`; this is a
    second safety net so a live API call can never slip into the test suite.
    """
    def guard(*args, **kwargs):
        raise RuntimeError("Network access is disabled in tests")

    monkeypatch.setattr(socket.socket, "connect", guard)
    monkeypatch.setattr(socket, "create_connection", guard)


@pytest.fixture
def sleeps():
    """Pass `sleep=sleeps.append` to record backoff delays instead of waiting."""
    return []


@pytest.fixture
def fake_db(monkeypatch):
    """In-memory stand-in for the db module, so run() is testable without Postgres."""

    class FakeDB:
        conn = MagicMock()  # supports `with conn:` and `with conn.cursor() as cur:`

        def __init__(self):
            self.inserted = []
            self.hwm = None

    fake = FakeDB()
    monkeypatch.setattr(main.db, "ensure_tables", lambda cur: None)
    monkeypatch.setattr(main.db, "get_high_water_mark", lambda cur, source: fake.hwm)
    monkeypatch.setattr(main.db, "insert_records", lambda cur, recs: fake.inserted.extend(recs) or len(recs))
    monkeypatch.setattr(main.db, "save_high_water_mark", lambda cur, source, hwm, rows: setattr(fake, "hwm", hwm))
    monkeypatch.setattr(main.db, "count_rows", lambda cur: len(fake.inserted))
    return fake


def make_product(i: int, updated_at: str = "2026-01-01T00:00:00.000Z") -> dict:
    return {
        "id": i,
        "title": f"Product {i}",
        "price": 9.99,
        "meta": {"createdAt": "2025-12-01T00:00:00.000Z", "updatedAt": updated_at},
    }

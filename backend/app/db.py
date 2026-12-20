"""SQLite receipt store (the internal ledger).

Stellar provides the public transaction hash; this database stores the
licence receipt that hash paid for. The DB file is gitignored.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path

from . import config

_lock = threading.Lock()
_stores: dict[str, "ReceiptStore"] = {}


class ReceiptStore:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS receipts (
                    id TEXT PRIMARY KEY,
                    asset_id TEXT NOT NULL,
                    stellar_tx_hash TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                )
                """
            )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def next_receipt_id(self) -> str:
        with _lock, self._connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]
        n = count + 1
        while self.get(f"receipt_{n:03d}") is not None:
            n += 1
        return f"receipt_{n:03d}"

    def save(self, receipt: dict) -> None:
        with _lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO receipts (id, asset_id, stellar_tx_hash, payload)"
                " VALUES (?, ?, ?, ?)",
                (
                    receipt["id"],
                    receipt["asset_id"],
                    receipt["stellar_tx_hash"],
                    json.dumps(receipt),
                ),
            )

    def get(self, receipt_id: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload FROM receipts WHERE id = ?", (receipt_id,)
            ).fetchone()
        return json.loads(row[0]) if row else None


def get_store() -> ReceiptStore:
    path = config.db_path()
    key = str(path)
    if key not in _stores:
        _stores[key] = ReceiptStore(path)
    return _stores[key]

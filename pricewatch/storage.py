"""Price history stored in a small SQLite database (and exportable to CSV)."""

from __future__ import annotations

import csv
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS prices (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    product    TEXT    NOT NULL,
    url        TEXT    NOT NULL,
    price      REAL    NOT NULL,
    currency   TEXT,
    checked_at TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_prices_product ON prices(product, checked_at);
"""


class PriceStore:
    def __init__(self, path: str | Path = "data/prices.db"):
        self.path = Path(path)
        if str(path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(path))
        self.conn.executescript(SCHEMA)

    def last_price(self, product: str) -> float | None:
        row = self.conn.execute(
            "SELECT price FROM prices WHERE product = ? ORDER BY checked_at DESC, id DESC LIMIT 1",
            (product,),
        ).fetchone()
        return row[0] if row else None

    def lowest_price(self, product: str) -> float | None:
        row = self.conn.execute("SELECT MIN(price) FROM prices WHERE product = ?", (product,)).fetchone()
        return row[0] if row else None

    def add(self, product: str, url: str, price: float, currency: str | None, when: datetime | None = None):
        when = when or datetime.now(timezone.utc)
        self.conn.execute(
            "INSERT INTO prices (product, url, price, currency, checked_at) VALUES (?, ?, ?, ?, ?)",
            (product, url, price, currency, when.isoformat(timespec="seconds")),
        )
        self.conn.commit()

    def history(self, product: str | None = None) -> list[tuple]:
        sql = "SELECT product, price, currency, checked_at FROM prices"
        args: tuple = ()
        if product:
            sql += " WHERE product = ?"
            args = (product,)
        return self.conn.execute(sql + " ORDER BY checked_at, id", args).fetchall()

    def export_csv(self, path: str | Path) -> int:
        rows = self.history()
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["product", "price", "currency", "checked_at"])
            writer.writerows(rows)
        return len(rows)

    def close(self):
        self.conn.close()

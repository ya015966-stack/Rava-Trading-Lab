from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA = """
CREATE TABLE IF NOT EXISTS strategies (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    spec_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS backtests (
    id TEXT PRIMARY KEY,
    strategy_id TEXT NOT NULL,
    request_json TEXT NOT NULL,
    status TEXT NOT NULL,
    report_json TEXT,
    error TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY(strategy_id) REFERENCES strategies(id)
);
CREATE INDEX IF NOT EXISTS idx_backtests_strategy_id ON backtests(strategy_id);
"""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, path: str | Path):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(SCHEMA)

    def create_strategy(self, strategy_id: str, name: str, spec: dict[str, Any]) -> dict[str, Any]:
        created_at = utc_now()
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO strategies(id, name, spec_json, created_at) VALUES (?, ?, ?, ?)",
                (strategy_id, name, json.dumps(spec, separators=(",", ":")), created_at),
            )
        return {"id": strategy_id, "name": name, "spec": spec, "created_at": created_at}

    def list_strategies(self) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT id, name, spec_json, created_at FROM strategies ORDER BY created_at DESC"
            ).fetchall()
        return [self._strategy(row) for row in rows]

    def get_strategy(self, strategy_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT id, name, spec_json, created_at FROM strategies WHERE id = ?", (strategy_id,)
            ).fetchone()
        return self._strategy(row) if row else None

    @staticmethod
    def _strategy(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "name": row["name"],
            "spec": json.loads(row["spec_json"]),
            "created_at": row["created_at"],
        }

    def create_backtest(self, backtest_id: str, strategy_id: str, request: dict[str, Any]) -> dict[str, Any]:
        created_at = utc_now()
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO backtests(id, strategy_id, request_json, status, created_at) VALUES (?, ?, ?, ?, ?)",
                (backtest_id, strategy_id, json.dumps(request, separators=(",", ":")), "running", created_at),
            )
        return {"id": backtest_id, "strategy_id": strategy_id, "status": "running", "created_at": created_at}

    def complete_backtest(self, backtest_id: str, report: dict[str, Any]) -> None:
        with self.connect() as connection:
            connection.execute(
                "UPDATE backtests SET status = ?, report_json = ? WHERE id = ?",
                ("completed", json.dumps(report, separators=(",", ":"), allow_nan=False), backtest_id),
            )

    def fail_backtest(self, backtest_id: str, error: str) -> None:
        with self.connect() as connection:
            connection.execute(
                "UPDATE backtests SET status = ?, error = ? WHERE id = ?",
                ("failed", error, backtest_id),
            )

    def get_backtest(self, backtest_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT id, strategy_id, request_json, status, report_json, error, created_at "
                "FROM backtests WHERE id = ?",
                (backtest_id,),
            ).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "strategy_id": row["strategy_id"],
            "status": row["status"],
            "request": json.loads(row["request_json"]),
            "report": json.loads(row["report_json"]) if row["report_json"] else None,
            "error": row["error"],
            "created_at": row["created_at"],
        }

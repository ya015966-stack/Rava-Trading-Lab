from __future__ import annotations

import copy
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import create_app


ROOT = Path(__file__).resolve().parents[2]


class BackendApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.client = TestClient(create_app(Path(self.temp_dir.name) / "test.sqlite3"))
        self.strategy = json.loads(
            (ROOT / "strategy-spec/examples/xauusd_m5_research.json").read_text(encoding="utf-8")
        )
        self.costs = {
            "spread_price": 0.0,
            "slippage_price_per_side": 0.0,
            "commission_per_lot_per_side": 0.0,
            "price_value_per_unit_per_lot": 1.0,
            "minimum_lot": 0.01,
            "lot_step": 0.01,
            "maximum_lot": 1.0,
        }
        self.bars = []
        for index in range(70):
            close = 1900.0 + (index % 10) * 0.5
            timestamp = datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=5 * index)
            self.bars.append(
                {
                    "symbol": "XAUUSD",
                    "timeframe": "M5",
                    "timestamp": timestamp.isoformat().replace("+00:00", "Z"),
                    "open": close - 0.2,
                    "high": close + 0.4,
                    "low": close - 0.4,
                    "close": close,
                    "volume": 100.0,
                    "is_closed": True,
                }
            )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_health(self) -> None:
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_strategy_create_list_get_and_duplicate(self) -> None:
        response = self.client.post("/api/v1/strategies", json={"spec": self.strategy})
        self.assertEqual(response.status_code, 201)
        created = response.json()
        self.assertEqual(created["id"], self.strategy["identity"]["id"])
        self.assertEqual(self.client.get("/api/v1/strategies").json()["items"][0]["id"], created["id"])
        fetched = self.client.get(f"/api/v1/strategies/{created['id']}")
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.json()["spec"], self.strategy)
        self.assertEqual(
            self.client.post("/api/v1/strategies", json={"spec": self.strategy}).status_code,
            409,
        )

    def test_strategy_validation_and_not_found(self) -> None:
        invalid = copy.deepcopy(self.strategy)
        invalid["identity"]["id"] = "bad"
        invalid["market"]["symbol"] = ""
        self.assertEqual(self.client.post("/api/v1/strategies", json={"spec": invalid}).status_code, 422)
        self.assertEqual(self.client.get("/api/v1/strategies/missing").status_code, 404)

    def test_backtest_create_and_get(self) -> None:
        self.client.post("/api/v1/strategies", json={"spec": self.strategy})
        payload = {
            "strategy_id": self.strategy["identity"]["id"],
            "bars": self.bars,
            "costs": self.costs,
            "initial_balance": 10000.0,
        }
        response = self.client.post("/api/v1/backtests", json=payload)
        self.assertEqual(response.status_code, 201, response.text)
        result = response.json()
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["report"]["strategy"]["id"], self.strategy["identity"]["id"])
        fetched = self.client.get(f"/api/v1/backtests/{result['id']}")
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.json()["status"], "completed")
        self.assertIsNotNone(fetched.json()["report"])

    def test_backtest_rejects_unknown_strategy_and_bad_costs(self) -> None:
        payload = {
            "strategy_id": "missing",
            "bars": self.bars,
            "costs": self.costs,
            "initial_balance": 10000.0,
        }
        self.assertEqual(self.client.post("/api/v1/backtests", json=payload).status_code, 404)
        self.client.post("/api/v1/strategies", json={"spec": self.strategy})
        payload["strategy_id"] = self.strategy["identity"]["id"]
        payload["costs"] = {"spread_price": 0.1}
        self.assertEqual(self.client.post("/api/v1/backtests", json=payload).status_code, 422)
        self.assertEqual(self.client.get("/api/v1/backtests/missing").status_code, 404)


if __name__ == "__main__":
    unittest.main()

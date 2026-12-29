from __future__ import annotations

import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
STRATEGY_SPEC = ROOT / "strategy-spec"
if str(STRATEGY_SPEC) not in sys.path:
    sys.path.insert(0, str(STRATEGY_SPEC))

from backtest_cli import build_report  # noqa: E402
from backtest_costs import BacktestCostModel  # noqa: E402
from backtest_engine import BacktestEngineError  # noqa: E402
from validate import validate_strategy  # noqa: E402


def validate_spec(spec: dict[str, Any]) -> None:
    errors = validate_strategy(spec)
    if errors:
        raise ValueError("invalid strategy: " + "; ".join(errors))


def execute_backtest(
    spec: dict[str, Any],
    bars: list[dict[str, Any]],
    costs: dict[str, Any],
    *,
    initial_balance: float,
    point_size: float | None,
    split_timestamp: str | None,
) -> dict[str, Any]:
    validate_spec(spec)
    try:
        cost_model = BacktestCostModel(**costs)
        return build_report(
            spec,
            bars,
            cost_model,
            initial_balance=initial_balance,
            point_size=point_size,
            split_timestamp=split_timestamp,
        )
    except (BacktestEngineError, TypeError, ValueError) as exc:
        raise ValueError(str(exc)) from exc

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrategyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spec: dict[str, Any]


class BacktestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    strategy_id: str = Field(min_length=1, max_length=128)
    bars: list[dict[str, Any]] = Field(min_length=1)
    costs: dict[str, Any]
    initial_balance: float = Field(gt=0)
    point_size: float | None = Field(default=None, gt=0)
    split_timestamp: str | None = None

    @field_validator("bars")
    @classmethod
    def bars_are_objects(cls, value: list[dict[str, Any]]) -> list[dict[str, Any]]:
        required = {"symbol", "timeframe", "timestamp", "open", "high", "low", "close", "volume", "is_closed"}
        for index, bar in enumerate(value):
            missing = sorted(required - set(bar))
            if missing:
                raise ValueError(f"bar {index} is missing required fields: {', '.join(missing)}")
        return value


class ApiError(BaseModel):
    detail: str

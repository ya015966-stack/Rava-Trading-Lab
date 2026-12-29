from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse

from .backtest_adapter import execute_backtest, validate_spec
from .database import Database
from .schemas import BacktestCreate, StrategyCreate


DEFAULT_DATABASE = Path(os.getenv("RAVA_DATABASE_PATH", "data/rava.sqlite3"))


def create_app(database_path: str | Path | None = None) -> FastAPI:
    database = Database(database_path or DEFAULT_DATABASE)
    app = FastAPI(
        title="Rava Trading Lab Backend",
        version="0.1.0",
        description="Local MVP API for Strategy Specification v1 research backtests.",
    )
    app.state.database = database

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/v1/strategies", status_code=status.HTTP_201_CREATED)
    def create_strategy(payload: StrategyCreate):
        try:
            validate_spec(payload.spec)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        identity = payload.spec["identity"]
        strategy_id = identity["id"]
        if database.get_strategy(strategy_id):
            raise HTTPException(status_code=409, detail=f"strategy already exists: {strategy_id}")
        try:
            return database.create_strategy(strategy_id, identity["name"], payload.spec)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"could not store strategy: {exc}") from exc

    @app.get("/api/v1/strategies")
    def list_strategies():
        return {"items": database.list_strategies()}

    @app.get("/api/v1/strategies/{strategy_id}")
    def get_strategy(strategy_id: str):
        strategy = database.get_strategy(strategy_id)
        if not strategy:
            raise HTTPException(status_code=404, detail="strategy not found")
        return strategy

    @app.post("/api/v1/backtests", status_code=status.HTTP_201_CREATED)
    def create_backtest(payload: BacktestCreate):
        strategy = database.get_strategy(payload.strategy_id)
        if not strategy:
            raise HTTPException(status_code=404, detail="strategy not found")
        backtest_id = str(uuid4())
        request = payload.model_dump()
        record = database.create_backtest(backtest_id, payload.strategy_id, request)
        try:
            report = execute_backtest(
                strategy["spec"],
                payload.bars,
                payload.costs,
                initial_balance=payload.initial_balance,
                point_size=payload.point_size,
                split_timestamp=payload.split_timestamp,
            )
            database.complete_backtest(backtest_id, report)
        except (ValueError, TypeError) as exc:
            database.fail_backtest(backtest_id, str(exc))
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {**record, "status": "completed", "report": report}

    @app.get("/api/v1/backtests/{backtest_id}")
    def get_backtest(backtest_id: str):
        backtest = database.get_backtest(backtest_id)
        if not backtest:
            raise HTTPException(status_code=404, detail="backtest not found")
        return backtest

    @app.exception_handler(ValueError)
    async def value_error_handler(_, exc: ValueError):
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    return app


app = create_app()

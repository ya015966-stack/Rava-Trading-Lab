# Rava Trading Lab Backend MVP

این Backend سبک برای اجرای پژوهشی Strategy Specification v1 روی Backtest Engine موجود طراحی شده است. در این نسخه هیچ اتصال به کارگزاری، MT5، حساب معاملاتی یا سیستم ارسال سفارش وجود ندارد.

## نصب

از ریشه مخزن اجرا کنید:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

## اجرا

```bash
uvicorn backend.main:app --reload
```

به‌صورت پیش‌فرض SQLite در `data/rava.sqlite3` ساخته می‌شود. برای تغییر مسیر:

```bash
RAVA_DATABASE_PATH=/tmp/rava.sqlite3 uvicorn backend.main:app
```

مستندات OpenAPI در `/docs` و `/redoc` در دسترس است.

## API

### ثبت استراتژی

`POST /api/v1/strategies`

```json
{"spec": {"schema_version": "1.0.0", "identity": {}, "market": {}, "indicators": [], "entry_rules": {}, "risk": {}, "partial_exits": []}}
```

`spec` مستقیماً با Strategy Specification v1 اعتبارسنجی می‌شود و شناسه آن از `spec.identity.id` گرفته می‌شود.

### اجرای بک‌تست

`POST /api/v1/backtests`

درخواست شامل `strategy_id`، آرایه کامل کندل‌های بسته‌شده، و هزینه‌های صریح کارگزاری است. Backend هیچ مقدار پیش‌فرضی برای spread، slippage، commission، contract size یا lot constraints حدس نمی‌زند.

```json
{
  "strategy_id": "xauusd-m5-research-001",
  "bars": [],
  "costs": {
    "spread_price": 0.0,
    "slippage_price_per_side": 0.0,
    "commission_per_lot_per_side": 0.0,
    "price_value_per_unit_per_lot": 1.0,
    "minimum_lot": 0.01,
    "lot_step": 0.01,
    "maximum_lot": 1.0
  },
  "initial_balance": 10000.0,
  "point_size": null,
  "split_timestamp": null
}
```

نتیجه در SQLite ذخیره می‌شود و با `GET /api/v1/backtests/{id}` قابل بازیابی است.

## تست

```bash
python -m unittest discover -s tests/strategy_spec -v
python -m pytest -q tests/backend
```

اجرای بک‌تست در این MVP هم‌زمان و داخل همان درخواست HTTP انجام می‌شود؛ برای داده‌های بزرگ، مرحله بعدی باید job queue و اجرای غیرهم‌زمان اضافه کند. این پروژه فقط برای تحقیق و paper/research backtest است و هیچ سفارش واقعی یا آزمایشی ارسال نمی‌کند.

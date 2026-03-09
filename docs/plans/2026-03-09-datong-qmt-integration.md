# Datong QMT Trade Data Integration Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a stable trade-data pipeline for Datong Securities using the user’s always-on Windows QMT machine as the account-side worker and the Linux server as the unified data, screening, and MCP layer.

**Architecture:** The Windows node runs the QMT connector, owns login state, and exports normalized account, position, order, trade, cashflow, and watchlist data. The server only receives normalized payloads, deduplicates and stores them, computes factors/screens, and exposes MCP/query interfaces. Web scraping is explicitly out-of-scope except as an emergency fallback.

**Tech Stack:** Python 3.11+, xtquant / miniQMT, FastAPI, Pydantic, DuckDB or Postgres, pytest, uv or pip, Windows Task Scheduler, systemd user service or OpenClaw cron for server-side jobs.

---

## Context and constraints

- Broker: Datong Securities
- QMT: already enabled
- Windows machine: always on
- Linux server: current OpenClaw host, suitable for storage / MCP / screening
- Priority order:
  1. QMT / miniQMT
  2. thin worker on Windows
  3. server-side unified warehouse
  4. MCP on top of unified warehouse
- Do **not** start with webpage automation.

## Directory layout to implement

```text
projects/datong-qmt-bridge/
├── pyproject.toml
├── README.md
├── .env.example
├── src/qmt_bridge/
│   ├── __init__.py
│   ├── config.py
│   ├── models.py
│   ├── dedup.py
│   ├── storage.py
│   ├── worker/
│   │   ├── __init__.py
│   │   ├── qmt_client.py
│   │   ├── collector.py
│   │   ├── scheduler.py
│   │   └── push_client.py
│   ├── server/
│   │   ├── __init__.py
│   │   ├── app.py
│   │   ├── ingest.py
│   │   ├── repository.py
│   │   └── screens.py
│   └── mcp/
│       ├── __init__.py
│       └── server.py
├── tests/
│   ├── test_models.py
│   ├── test_dedup.py
│   ├── test_storage.py
│   ├── test_ingest_api.py
│   ├── test_screens.py
│   └── fixtures/
│       └── sample_payloads.py
└── deploy/
    ├── windows-task-scheduler.ps1
    ├── windows-worker.env.example
    ├── linux-server.env.example
    ├── qmt-worker.xml
    └── systemd/
        └── qmt-bridge.service
```

## Canonical tables

- `accounts_snapshots`
- `positions_snapshots`
- `orders`
- `trades`
- `cashflows`
- `watchlists`
- `sync_runs`
- `ingest_events`

Primary dedup keys:
- trades: `source + account_id + trade_id`; fallback `trade_date + symbol + side + price + quantity + amount`
- orders: `source + account_id + order_id`
- positions: `source + account_id + snapshot_date + symbol`
- watchlists: `source_app + group_name + symbol`
- sync_runs: `worker_id + started_at`

---

### Task 1: Define normalized models and config

**Files:**
- Create: `projects/datong-qmt-bridge/src/qmt_bridge/config.py`
- Create: `projects/datong-qmt-bridge/src/qmt_bridge/models.py`
- Create: `projects/datong-qmt-bridge/tests/test_models.py`
- Create: `projects/datong-qmt-bridge/.env.example`

**Step 1: Write the failing tests**

```python
from qmt_bridge.models import TradeRecord, PositionSnapshot


def test_trade_record_normalizes_symbol_and_market():
    rec = TradeRecord(
        source="qmt",
        account_id="A001",
        trade_id="T123",
        trade_date="2026-03-09T09:35:00+08:00",
        symbol="600036",
        market="SH",
        side="BUY",
        price=35.5,
        quantity=100,
        amount=3550.0,
    )
    assert rec.symbol == "600036.SH"


def test_position_snapshot_requires_snapshot_time():
    PositionSnapshot(
        source="qmt",
        account_id="A001",
        snapshot_time="2026-03-09T15:01:00+08:00",
        symbol="000001.SZ",
        quantity=100,
        available_quantity=100,
        cost_price=10.0,
        market_value=1010.0,
    )
```

**Step 2: Run test to verify it fails**

Run: `pytest projects/datong-qmt-bridge/tests/test_models.py -v`
Expected: FAIL with import errors or missing model definitions.

**Step 3: Write minimal implementation**

```python
# models.py
from pydantic import BaseModel, field_validator

class TradeRecord(BaseModel):
    source: str
    account_id: str
    trade_id: str | None = None
    trade_date: str
    symbol: str
    market: str
    side: str
    price: float
    quantity: int
    amount: float

    @field_validator("symbol")
    @classmethod
    def normalize_symbol(cls, value: str, info):
        market = info.data.get("market")
        if "." in value or not market:
            return value
        return f"{value}.{market.upper()}"
```

**Step 4: Run test to verify it passes**

Run: `pytest projects/datong-qmt-bridge/tests/test_models.py -v`
Expected: PASS.

**Step 5: Commit**

```bash
git add projects/datong-qmt-bridge/src/qmt_bridge/config.py \
        projects/datong-qmt-bridge/src/qmt_bridge/models.py \
        projects/datong-qmt-bridge/tests/test_models.py \
        projects/datong-qmt-bridge/.env.example
git commit -m "feat: define qmt bridge config and normalized models"
```

---

### Task 2: Build dedup and storage primitives

**Files:**
- Create: `projects/datong-qmt-bridge/src/qmt_bridge/dedup.py`
- Create: `projects/datong-qmt-bridge/src/qmt_bridge/storage.py`
- Create: `projects/datong-qmt-bridge/tests/test_dedup.py`
- Create: `projects/datong-qmt-bridge/tests/test_storage.py`

**Step 1: Write the failing tests**

```python
from qmt_bridge.dedup import trade_dedup_key


def test_trade_dedup_key_prefers_trade_id():
    rec = {
        "source": "qmt",
        "account_id": "A001",
        "trade_id": "T123",
        "trade_date": "2026-03-09T09:35:00+08:00",
        "symbol": "600036.SH",
        "side": "BUY",
        "price": 35.5,
        "quantity": 100,
        "amount": 3550.0,
    }
    assert trade_dedup_key(rec) == "qmt|A001|T123"
```

**Step 2: Run test to verify it fails**

Run: `pytest projects/datong-qmt-bridge/tests/test_dedup.py projects/datong-qmt-bridge/tests/test_storage.py -v`
Expected: FAIL because dedup and storage helpers do not exist.

**Step 3: Write minimal implementation**

```python
# dedup.py
import hashlib


def trade_dedup_key(rec: dict) -> str:
    if rec.get("trade_id"):
        return f"{rec['source']}|{rec['account_id']}|{rec['trade_id']}"
    raw = "|".join(str(rec[k]) for k in [
        "source", "account_id", "trade_date", "symbol", "side", "price", "quantity", "amount"
    ])
    return hashlib.sha256(raw.encode()).hexdigest()
```

**Step 4: Run test to verify it passes**

Run: `pytest projects/datong-qmt-bridge/tests/test_dedup.py projects/datong-qmt-bridge/tests/test_storage.py -v`
Expected: PASS.

**Step 5: Commit**

```bash
git add projects/datong-qmt-bridge/src/qmt_bridge/dedup.py \
        projects/datong-qmt-bridge/src/qmt_bridge/storage.py \
        projects/datong-qmt-bridge/tests/test_dedup.py \
        projects/datong-qmt-bridge/tests/test_storage.py
git commit -m "feat: add dedup keys and storage primitives"
```

---

### Task 3: Implement Windows-side QMT collector

**Files:**
- Create: `projects/datong-qmt-bridge/src/qmt_bridge/worker/qmt_client.py`
- Create: `projects/datong-qmt-bridge/src/qmt_bridge/worker/collector.py`
- Create: `projects/datong-qmt-bridge/tests/fixtures/sample_payloads.py`
- Modify: `projects/datong-qmt-bridge/tests/test_models.py`

**Step 1: Write the failing test**

```python
from qmt_bridge.worker.collector import normalize_trade_row


def test_normalize_qmt_trade_row_maps_fields():
    row = {
        "stock_code": "600036.SH",
        "traded_id": "0303222200422222",
        "traded_time": 1710000000,
        "traded_price": 35.5,
        "traded_volume": 100,
        "traded_amount": 3550.0,
        "order_type_name": "买入",
        "account_id": "A001",
    }
    rec = normalize_trade_row(row)
    assert rec.trade_id == "0303222200422222"
    assert rec.side == "BUY"
```

**Step 2: Run test to verify it fails**

Run: `pytest projects/datong-qmt-bridge/tests/test_models.py -v`
Expected: FAIL because collector functions do not exist.

**Step 3: Write minimal implementation**

```python
# collector.py
from qmt_bridge.models import TradeRecord

SIDE_MAP = {"买入": "BUY", "卖出": "SELL"}


def normalize_trade_row(row: dict) -> TradeRecord:
    return TradeRecord(
        source="qmt",
        account_id=row["account_id"],
        trade_id=row.get("traded_id"),
        trade_date=str(row["traded_time"]),
        symbol=row["stock_code"],
        market=row["stock_code"].split(".")[-1],
        side=SIDE_MAP[row["order_type_name"]],
        price=row["traded_price"],
        quantity=row["traded_volume"],
        amount=row["traded_amount"],
    )
```

**Step 4: Run test to verify it passes**

Run: `pytest projects/datong-qmt-bridge/tests/test_models.py -v`
Expected: PASS.

**Step 5: Commit**

```bash
git add projects/datong-qmt-bridge/src/qmt_bridge/worker/qmt_client.py \
        projects/datong-qmt-bridge/src/qmt_bridge/worker/collector.py \
        projects/datong-qmt-bridge/tests/test_models.py \
        projects/datong-qmt-bridge/tests/fixtures/sample_payloads.py
git commit -m "feat: add qmt collector normalization"
```

---

### Task 4: Implement server ingestion API

**Files:**
- Create: `projects/datong-qmt-bridge/src/qmt_bridge/server/app.py`
- Create: `projects/datong-qmt-bridge/src/qmt_bridge/server/ingest.py`
- Create: `projects/datong-qmt-bridge/src/qmt_bridge/server/repository.py`
- Create: `projects/datong-qmt-bridge/tests/test_ingest_api.py`

**Step 1: Write the failing test**

```python
from fastapi.testclient import TestClient
from qmt_bridge.server.app import app


def test_ingest_accepts_trade_payload():
    client = TestClient(app)
    payload = {
        "worker_id": "datong-win-01",
        "trades": [{
            "source": "qmt",
            "account_id": "A001",
            "trade_id": "T123",
            "trade_date": "2026-03-09T09:35:00+08:00",
            "symbol": "600036.SH",
            "market": "SH",
            "side": "BUY",
            "price": 35.5,
            "quantity": 100,
            "amount": 3550.0,
        }]
    }
    resp = client.post("/ingest", json=payload)
    assert resp.status_code == 200
    assert resp.json()["accepted"] == 1
```

**Step 2: Run test to verify it fails**

Run: `pytest projects/datong-qmt-bridge/tests/test_ingest_api.py -v`
Expected: FAIL because app and route do not exist.

**Step 3: Write minimal implementation**

```python
# app.py
from fastapi import FastAPI
from qmt_bridge.server.ingest import router

app = FastAPI(title="Datong QMT Bridge")
app.include_router(router)
```

```python
# ingest.py
from fastapi import APIRouter

router = APIRouter()

@router.post("/ingest")
def ingest(payload: dict):
    accepted = len(payload.get("trades", []))
    return {"accepted": accepted, "status": "ok"}
```

**Step 4: Run test to verify it passes**

Run: `pytest projects/datong-qmt-bridge/tests/test_ingest_api.py -v`
Expected: PASS.

**Step 5: Commit**

```bash
git add projects/datong-qmt-bridge/src/qmt_bridge/server/app.py \
        projects/datong-qmt-bridge/src/qmt_bridge/server/ingest.py \
        projects/datong-qmt-bridge/src/qmt_bridge/server/repository.py \
        projects/datong-qmt-bridge/tests/test_ingest_api.py
git commit -m "feat: add ingest api for qmt worker payloads"
```

---

### Task 5: Add Windows push client and scheduler

**Files:**
- Create: `projects/datong-qmt-bridge/src/qmt_bridge/worker/push_client.py`
- Create: `projects/datong-qmt-bridge/src/qmt_bridge/worker/scheduler.py`
- Create: `projects/datong-qmt-bridge/deploy/windows-task-scheduler.ps1`
- Create: `projects/datong-qmt-bridge/deploy/qmt-worker.xml`

**Step 1: Write the failing test**

```python
from qmt_bridge.worker.push_client import chunk_payload


def test_chunk_payload_splits_large_trade_batches():
    trades = [{"trade_id": str(i)} for i in range(2500)]
    batches = list(chunk_payload(trades, size=1000))
    assert [len(x) for x in batches] == [1000, 1000, 500]
```

**Step 2: Run test to verify it fails**

Run: `pytest projects/datong-qmt-bridge/tests/test_storage.py -v`
Expected: FAIL because push helper does not exist.

**Step 3: Write minimal implementation**

```python
def chunk_payload(items: list[dict], size: int = 1000):
    for i in range(0, len(items), size):
        yield items[i:i + size]
```

**Step 4: Run test to verify it passes**

Run: `pytest projects/datong-qmt-bridge/tests/test_storage.py -v`
Expected: PASS.

**Step 5: Commit**

```bash
git add projects/datong-qmt-bridge/src/qmt_bridge/worker/push_client.py \
        projects/datong-qmt-bridge/src/qmt_bridge/worker/scheduler.py \
        projects/datong-qmt-bridge/deploy/windows-task-scheduler.ps1 \
        projects/datong-qmt-bridge/deploy/qmt-worker.xml
git commit -m "feat: add windows worker push client and scheduler"
```

---

### Task 6: Implement factor and screening layer on server

**Files:**
- Create: `projects/datong-qmt-bridge/src/qmt_bridge/server/screens.py`
- Create: `projects/datong-qmt-bridge/tests/test_screens.py`
- Modify: `projects/datong-qmt-bridge/src/qmt_bridge/storage.py`

**Step 1: Write the failing test**

```python
from qmt_bridge.server.screens import breakout_screen


def test_breakout_screen_flags_120d_high_breakout():
    rows = [
        {"symbol": "600036.SH", "close": 10.0, "high_120": 9.9, "volume_ratio": 1.8}
    ]
    result = breakout_screen(rows)
    assert result[0]["signal"] == "BREAKOUT"
```

**Step 2: Run test to verify it fails**

Run: `pytest projects/datong-qmt-bridge/tests/test_screens.py -v`
Expected: FAIL because screen functions do not exist.

**Step 3: Write minimal implementation**

```python
def breakout_screen(rows: list[dict]) -> list[dict]:
    out = []
    for row in rows:
        signal = "BREAKOUT" if row["close"] > row["high_120"] and row["volume_ratio"] >= 1.5 else "NONE"
        out.append({**row, "signal": signal})
    return out
```

**Step 4: Run test to verify it passes**

Run: `pytest projects/datong-qmt-bridge/tests/test_screens.py -v`
Expected: PASS.

**Step 5: Commit**

```bash
git add projects/datong-qmt-bridge/src/qmt_bridge/server/screens.py \
        projects/datong-qmt-bridge/tests/test_screens.py \
        projects/datong-qmt-bridge/src/qmt_bridge/storage.py
git commit -m "feat: add initial breakout screening logic"
```

---

### Task 7: Expose MCP on top of unified warehouse

**Files:**
- Create: `projects/datong-qmt-bridge/src/qmt_bridge/mcp/server.py`
- Modify: `projects/datong-qmt-bridge/pyproject.toml`
- Modify: `projects/datong-qmt-bridge/README.md`

**Step 1: Write the failing test**

```python
from qmt_bridge.mcp.server import list_tools


def test_mcp_server_exposes_expected_tools():
    tools = list_tools()
    assert set(tools) >= {"sync_trades", "get_positions", "screen_stocks", "get_watchlists"}
```

**Step 2: Run test to verify it fails**

Run: `pytest projects/datong-qmt-bridge/tests/test_screens.py -v`
Expected: FAIL because MCP tool registry does not exist.

**Step 3: Write minimal implementation**

```python
def list_tools() -> list[str]:
    return ["sync_trades", "get_positions", "screen_stocks", "get_watchlists"]
```

**Step 4: Run test to verify it passes**

Run: `pytest projects/datong-qmt-bridge/tests/test_screens.py -v`
Expected: PASS.

**Step 5: Commit**

```bash
git add projects/datong-qmt-bridge/src/qmt_bridge/mcp/server.py \
        projects/datong-qmt-bridge/pyproject.toml \
        projects/datong-qmt-bridge/README.md
git commit -m "feat: expose unified qmt warehouse via mcp"
```

---

### Task 8: Deployment, runbook, and smoke tests

**Files:**
- Create: `projects/datong-qmt-bridge/README.md`
- Create: `projects/datong-qmt-bridge/deploy/windows-worker.env.example`
- Create: `projects/datong-qmt-bridge/deploy/linux-server.env.example`
- Create: `projects/datong-qmt-bridge/deploy/systemd/qmt-bridge.service`

**Step 1: Write the failing smoke checklist**

```text
1. Windows QMT logged in and reachable
2. Worker can fetch positions
3. Worker can POST to server /ingest
4. Server storage contains latest position snapshot
5. MCP tool get_positions returns rows
6. screen_stocks returns at least one structured result or an empty list without crashing
```

**Step 2: Run smoke commands and confirm missing docs**

Run:
- `uvicorn qmt_bridge.server.app:app --reload`
- `pytest projects/datong-qmt-bridge/tests -v`
Expected: docs/runbook missing or incomplete.

**Step 3: Write minimal implementation**

Add README sections covering:
- Windows prerequisites
- QMT login mode requirements
- first sync
- retry behavior
- dedup logic
- backfill plan
- MCP startup command
- failure recovery

**Step 4: Run verification**

Run:
- `pytest projects/datong-qmt-bridge/tests -v`
- `python -m qmt_bridge.mcp.server`
Expected: tests PASS; MCP server starts cleanly.

**Step 5: Commit**

```bash
git add projects/datong-qmt-bridge/README.md \
        projects/datong-qmt-bridge/deploy/windows-worker.env.example \
        projects/datong-qmt-bridge/deploy/linux-server.env.example \
        projects/datong-qmt-bridge/deploy/systemd/qmt-bridge.service
git commit -m "docs: add deployment and runbook for datong qmt bridge"
```

---

## Recommended operating model

### Windows worker responsibilities
- Hold QMT login state
- Poll and normalize:
  - account balance
  - positions snapshot
  - today orders
  - today trades
  - optional watchlists
- Backfill historical trades where QMT exposes them; otherwise import broker exports into the same schema
- Push signed batches to server every 1 to 5 minutes during trading hours; every 30 to 60 minutes off-hours

### Server responsibilities
- Validate payloads
- Deduplicate and persist
- Maintain `sync_runs`
- Compute screens and factors
- Expose MCP and query APIs
- Keep broker-specific logic out of screening layer

### Backfill strategy
- Day 1: current balances, positions, today orders, today trades
- Day 2: broker export importer for historical trades / cashflows if QMT does not expose full history
- Day 3+: watchlist canonicalization and cross-platform sync only if needed

### Explicit non-goals for v1
- No webpage scraping
- No automatic order placement from MCP by default
- No multi-broker abstraction before Datong single-broker path is stable
- No heavy UI

## Verification checklist before production

- QMT login works in mini / independent mode when required by adapter
- Windows worker survives QMT reconnects
- Duplicate pushes do not duplicate rows
- Server restart does not lose ingested data
- MCP reads only unified tables, never raw broker objects
- One full trading day can run without manual babysitting

## Deliverable order

1. Models + storage
2. Windows collector
3. Ingest API
4. End-to-end sync
5. Screening logic
6. MCP wrapper
7. Historical importers

Plan complete and saved to `docs/plans/2026-03-09-datong-qmt-integration.md`. Two execution options:

**1. Subagent-Driven (this session)** - I dispatch fresh subagent per task, review between tasks, fast iteration

**2. Parallel Session (separate)** - Open new session with executing-plans, batch execution with checkpoints

Which approach?

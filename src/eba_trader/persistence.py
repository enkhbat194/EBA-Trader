from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

DEFAULT_DB_PATH = Path("/var/lib/eba-trader/eba_trader.db")


@dataclass(frozen=True)
class PositionRecord:
    position_id: str
    symbol: str
    side: str
    status: str
    entry_price: float
    quantity: float
    leverage: float = 1.0
    take_profit: float | None = None
    stop_loss: float | None = None
    opened_at: str | None = None
    closed_at: str | None = None
    exit_price: float | None = None
    realized_pnl: float | None = None
    strategy: str | None = None
    metadata: dict[str, Any] | None = None


class LedgerConflict(RuntimeError):
    """Transition conflicts with committed ledger state; do not publish it."""


class TradeLedger:
    """Small SQLite-backed state store for restart-safe paper/live metadata."""

    def __init__(self, path: str | Path = DEFAULT_DB_PATH) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA foreign_keys=ON")
            yield connection
            connection.commit()
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connection() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS positions (
                    position_id TEXT PRIMARY KEY,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL,
                    status TEXT NOT NULL,
                    entry_price REAL NOT NULL,
                    quantity REAL NOT NULL,
                    leverage REAL NOT NULL DEFAULT 1.0,
                    take_profit REAL,
                    stop_loss REAL,
                    opened_at TEXT,
                    closed_at TEXT,
                    exit_price REAL,
                    realized_pnl REAL,
                    strategy TEXT,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE INDEX IF NOT EXISTS idx_positions_status
                    ON positions(status);

                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    position_id TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    payload_json TEXT NOT NULL DEFAULT '{}'
                );

                CREATE INDEX IF NOT EXISTS idx_events_position_id
                    ON events(position_id);

                CREATE TABLE IF NOT EXISTS momentum_operations (
                    operation_id TEXT PRIMARY KEY,
                    request_json TEXT NOT NULL,
                    event_id INTEGER NOT NULL REFERENCES events(id)
                );
                """
            )

    def upsert_position(self, record: PositionRecord) -> None:
        with self._connection() as connection:
            self._write_position(connection, record)

    @staticmethod
    def _write_position(connection: sqlite3.Connection, record: PositionRecord) -> None:
        values = asdict(record)
        metadata_json = json.dumps(values.pop("metadata") or {}, separators=(",", ":"))
        connection.execute(
            """
            INSERT INTO positions (
                position_id, symbol, side, status, entry_price, quantity,
                leverage, take_profit, stop_loss, opened_at, closed_at,
                exit_price, realized_pnl, strategy, metadata_json
            ) VALUES (
                :position_id, :symbol, :side, :status, :entry_price, :quantity,
                :leverage, :take_profit, :stop_loss, :opened_at, :closed_at,
                :exit_price, :realized_pnl, :strategy, :metadata_json
            )
            ON CONFLICT(position_id) DO UPDATE SET
                symbol=excluded.symbol,
                side=excluded.side,
                status=excluded.status,
                entry_price=excluded.entry_price,
                quantity=excluded.quantity,
                leverage=excluded.leverage,
                take_profit=excluded.take_profit,
                stop_loss=excluded.stop_loss,
                opened_at=excluded.opened_at,
                closed_at=excluded.closed_at,
                exit_price=excluded.exit_price,
                realized_pnl=excluded.realized_pnl,
                strategy=excluded.strategy,
                metadata_json=excluded.metadata_json,
                updated_at=CURRENT_TIMESTAMP
            """,
            {**values, "metadata_json": metadata_json},
        )

    def write_momentum_transition(
        self,
        record: PositionRecord,
        event_type: str,
        *,
        operation_id: str,
        payload: dict[str, Any],
        expected_event_id: int | None = None,
    ) -> int:
        """Commit the paper position, event and idempotency receipt together.

        OPEN reserves a session. MARK/CLOSE require the revision observed by
        the caller, including zero for legacy positions without events.
        """
        status_by_event = {
            "FAST_MOMENTUM_OPEN": "OPEN",
            "FAST_MOMENTUM_MARK": "OPEN",
            "FAST_MOMENTUM_CLOSE": "CLOSED",
        }
        session = (record.metadata or {}).get("sessionKey")
        if (
            record.strategy != "FAST_MOMENTUM"
            or event_type not in status_by_event
            or record.status != status_by_event[event_type]
            or not isinstance(session, str)
            or not session.strip()
            or payload.get("sessionKey") != session
            or not operation_id.strip()
        ):
            raise ValueError("invalid momentum transition")
        opening = event_type == "FAST_MOMENTUM_OPEN"
        if opening and expected_event_id is not None:
            raise ValueError("OPEN cannot have an expected revision")
        if not opening and (
            type(expected_event_id) is not int or expected_event_id < 0
        ):
            raise ValueError("MARK/CLOSE require a nonnegative revision")
        request_json = json.dumps(
            [event_type, asdict(record), payload, expected_event_id],
            sort_keys=True, separators=(",", ":"), allow_nan=False,
        )
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            receipt = connection.execute(
                "SELECT request_json, event_id FROM momentum_operations WHERE operation_id=?",
                (operation_id,),
            ).fetchone()
            if receipt is not None:
                if receipt["request_json"] != request_json:
                    raise LedgerConflict("operation ID reused with different content")
                return int(receipt["event_id"])
            current = connection.execute(
                "SELECT * FROM positions WHERE position_id=?", (record.position_id,),
            ).fetchone()
            if opening:
                if current is not None:
                    raise LedgerConflict("position ID already exists")
                occupied = connection.execute(
                    """
                    SELECT 1 FROM positions
                    WHERE strategy=? AND status='OPEN'
                    AND CASE
                        WHEN NOT json_valid(metadata_json) THEN 1
                        WHEN json_type(metadata_json, '$.sessionKey') IS NOT 'text' THEN 1
                        WHEN trim(json_extract(metadata_json, '$.sessionKey')) = '' THEN 1
                        ELSE json_extract(metadata_json, '$.sessionKey') = ?
                    END LIMIT 1
                    """,
                    (record.strategy, session),
                ).fetchone()
                if occupied is not None:
                    raise LedgerConflict("session already has an open position")
            else:
                if (
                    current is None
                    or current["status"] != "OPEN"
                    or current["strategy"] != record.strategy
                ):
                    raise LedgerConflict("position is not open")
                try:
                    previous = json.loads(current["metadata_json"])
                except (TypeError, ValueError) as exc:
                    raise LedgerConflict("invalid existing position metadata") from exc
                if not isinstance(previous, dict) or previous.get("sessionKey") != session:
                    raise LedgerConflict("position session mismatch")
                revision = connection.execute(
                    "SELECT COALESCE(MAX(id), 0) FROM events WHERE position_id=?",
                    (record.position_id,),
                ).fetchone()[0]
                if revision != expected_event_id:
                    raise LedgerConflict("stale position revision")
                if "entrySignal" in previous:
                    record = replace(
                        record,
                        metadata={
                            **(record.metadata or {}),
                            "entrySignal": previous["entrySignal"],
                        },
                    )
            self._write_position(connection, record)
            cursor = connection.execute(
                "INSERT INTO events(event_type, position_id, payload_json) VALUES (?, ?, ?)",
                (event_type, record.position_id, json.dumps(payload, allow_nan=False)),
            )
            event_id = int(cursor.lastrowid)
            connection.execute(
                "INSERT INTO momentum_operations VALUES (?, ?, ?)",
                (operation_id, request_json, event_id),
            )
            return event_id

    def append_event(
        self,
        event_type: str,
        *,
        position_id: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> int:
        with self._connection() as connection:
            cursor = connection.execute(
                "INSERT INTO events(event_type, position_id, payload_json) VALUES (?, ?, ?)",
                (
                    event_type,
                    position_id,
                    json.dumps(payload or {}, separators=(",", ":")),
                ),
            )
            return int(cursor.lastrowid)

    def momentum_snapshot(self, session_key: str) -> list[dict[str, Any]]:
        """Read positions and event revisions from a single SQLite snapshot."""
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT p.*, (SELECT COALESCE(MAX(e.id), 0) FROM events e
                    WHERE e.position_id=p.position_id) AS event_revision
                FROM positions p WHERE p.strategy='FAST_MOMENTUM'
                AND CASE WHEN json_valid(p.metadata_json)
                    THEN json_extract(p.metadata_json, '$.sessionKey') = ?
                    ELSE 0 END
                ORDER BY COALESCE(p.opened_at, p.updated_at) DESC, p.position_id
                """,
                (session_key,),
            ).fetchall()
        return [self._row_to_position(row) for row in rows]

    def list_positions(self, status: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM positions"
        params: tuple[Any, ...] = ()
        if status:
            query += " WHERE status = ?"
            params = (status,)
        query += " ORDER BY COALESCE(opened_at, updated_at) DESC"
        with self._connection() as connection:
            rows = connection.execute(query, params).fetchall()
        return [self._row_to_position(row) for row in rows]

    def get_position(self, position_id: str) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM positions WHERE position_id = ?", (position_id,)
            ).fetchone()
        return self._row_to_position(row) if row else None

    def list_events(self, limit: int = 100) -> list[dict[str, Any]]:
        limit = max(1, min(limit, 1000))
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [
            {
                "id": row["id"],
                "event_type": row["event_type"],
                "position_id": row["position_id"],
                "created_at": row["created_at"],
                "payload": json.loads(row["payload_json"] or "{}"),
            }
            for row in rows
        ]

    @staticmethod
    def _row_to_position(row: sqlite3.Row) -> dict[str, Any]:
        data = dict(row)
        data["metadata"] = json.loads(data.pop("metadata_json") or "{}")
        return data

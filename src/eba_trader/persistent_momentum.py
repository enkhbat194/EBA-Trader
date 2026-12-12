from __future__ import annotations

import os
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .momentum_engine import (
    MARGIN_USD,
    MAX_RISK_USD,
    MomentumPaperEngine,
    MomentumPosition,
    MomentumTrade,
)
from .persistence import DEFAULT_DB_PATH, LedgerConflict, PositionRecord, TradeLedger
from .providers import CredentialEnvelope

STRATEGY_NAME = "FAST_MOMENTUM"


def _iso_from_ms(value: int | None) -> str | None:
    if value is None:
        return None
    return datetime.fromtimestamp(value / 1000.0, tz=UTC).isoformat()


def _ms_from_iso(value: str | None) -> int | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return int(parsed.timestamp() * 1000)


def ledger_from_env() -> TradeLedger:
    configured = os.getenv("EBA_LEDGER_DB", "").strip()
    if configured:
        path = Path(configured)
    elif hasattr(os, "geteuid") and os.geteuid() == 0:
        path = DEFAULT_DB_PATH
    else:
        path = Path(os.getenv("TMPDIR", "/tmp")) / "eba-trader" / "eba_trader.db"
    return TradeLedger(path)


class PersistentMomentumPaperEngine(MomentumPaperEngine):
    """Fast Momentum simulator backed by the shared SQLite TradeLedger.

    The parent engine remains responsible for signal/risk/P&L calculations.
    This class makes paper state restart-safe and auditable. It never sends
    Binance orders and does not change exchange leverage.
    """

    def __init__(
        self,
        *,
        ledger: TradeLedger,
        margin_usd: float = MARGIN_USD,
        max_risk_usd: float = MAX_RISK_USD,
    ) -> None:
        super().__init__(margin_usd=margin_usd, max_risk_usd=max_risk_usd)
        self._ledger = ledger
        self._lock = threading.RLock()
        self._revisions: dict[str, int] = {}

    def step(
        self,
        session_key: str,
        credentials: CredentialEnvelope,
        *,
        allow_entry: bool = True,
        now_ms: int | None = None,
    ) -> dict[str, Any]:
        # Serialize the parent engine and persistence within this instance.
        # SQLite revisions independently protect against other instances.
        with self._lock:
            self._restore_session(session_key)
            try:
                state = super().step(
                    session_key, credentials, allow_entry=allow_entry, now_ms=now_ms,
                )
                if state.get("event") == "MOMENTUM_MARK":
                    position = self._positions[session_key]
                    self._persist_open_position(
                        session_key, position,
                        event_type="FAST_MOMENTUM_MARK",
                        payload={
                            "sessionKey": session_key,
                            "markPrice": position.mark_price,
                            "grossPnlUsd": position.unrealized_gross_usd,
                            "netPnlUsd": position.unrealized_net_usd,
                        },
                    )
                return state
            except LedgerConflict:
                self._restore_session(session_key)
                return self._state_locked(
                    session_key, event="NO_ACTION", reason="LEDGER_CONFLICT",
                )
            except Exception:
                self._restore_session(session_key)
                raise

    def state(self, session_key: str) -> dict[str, Any]:
        with self._lock:
            self._restore_session(session_key)
            return super().state(session_key)

    def close(
        self,
        session_key: str,
        credentials: CredentialEnvelope,
        *,
        reason: str = "MANUAL_MOMENTUM_CLOSE",
        now_ms: int | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            self._restore_session(session_key)
            try:
                return super().close(
                    session_key, credentials, reason=reason, now_ms=now_ms,
                )
            except LedgerConflict:
                self._restore_session(session_key)
                return self._state_locked(
                    session_key, event="NO_ACTION", reason="LEDGER_CONFLICT",
                )
            except Exception:
                self._restore_session(session_key)
                raise

    def markers(self, session_key: str) -> list[dict[str, Any]]:
        with self._lock:
            self._restore_session(session_key)
            return super().markers(session_key)

    def _open_locked(
        self,
        session_key: str,
        signal: dict[str, Any],
        fee_rate: float,
        bid: float,
        ask: float,
        now_ms: int,
    ) -> tuple[bool, str]:
        opened, reason = super()._open_locked(
            session_key,
            signal,
            fee_rate,
            bid,
            ask,
            now_ms,
        )
        if opened:
            position = self._positions[session_key]
            try:
                self._persist_open_position(
                    session_key, position,
                    event_type="FAST_MOMENTUM_OPEN", signal=signal,
                    payload={
                        "sessionKey": session_key,
                        "side": position.side,
                        "entryPrice": position.entry_price,
                        "takeProfit": position.take_profit_price,
                        "stopLoss": position.stop_price,
                        "marginUsd": position.margin_usd,
                        "notionalUsd": position.notional_usd,
                        "effectiveLeverage": position.effective_leverage,
                        "score": position.score,
                        "signal": dict(signal),
                    },
                )
            except LedgerConflict:
                self._restore_session(session_key)
                return False, "LEDGER_CONFLICT"
            except Exception:
                self._restore_session(session_key)
                raise
        return opened, reason

    def _close_locked(
        self,
        session_key: str,
        position: MomentumPosition,
        exit_price: float,
        now_ms: int,
        reason: str,
    ) -> None:
        super()._close_locked(session_key, position, exit_price, now_ms, reason)
        record = PositionRecord(
            position_id=position.position_id,
            symbol=position.symbol,
            side=position.side,
            status="CLOSED",
            entry_price=position.entry_price,
            quantity=position.quantity,
            leverage=position.effective_leverage,
            take_profit=position.take_profit_price,
            stop_loss=position.stop_price,
            opened_at=_iso_from_ms(position.entry_time_ms),
            closed_at=_iso_from_ms(now_ms),
            exit_price=exit_price,
            realized_pnl=position.unrealized_net_usd,
            strategy=STRATEGY_NAME,
            metadata=self._metadata_for_position(
                session_key, position, exit_reason=reason, exit_time_ms=now_ms,
            ),
        )
        revision = self._revisions.get(session_key)
        try:
            self._ledger.write_momentum_transition(
                record, "FAST_MOMENTUM_CLOSE",
                operation_id=f"close:{position.position_id}:{revision}",
                expected_event_id=revision,
                payload={
                    "sessionKey": session_key,
                    "exitReason": reason,
                    "exitPrice": exit_price,
                    "grossPnlUsd": position.unrealized_gross_usd,
                    "netPnlUsd": position.unrealized_net_usd,
                    "entryFeeUsd": position.entry_fee_usd,
                    "exitFeeUsd": position.exit_fee_usd,
                },
            )
        except Exception:
            self._restore_session(session_key)
            raise
        self._revisions.pop(session_key, None)

    def _persist_open_position(
        self,
        session_key: str,
        position: MomentumPosition,
        *,
        event_type: str,
        payload: dict[str, Any],
        signal: dict[str, Any] | None = None,
    ) -> None:
        metadata = self._metadata_for_position(session_key, position)
        if signal is not None:
            metadata["entrySignal"] = dict(signal)
        record = PositionRecord(
            position_id=position.position_id,
            symbol=position.symbol,
            side=position.side,
            status="OPEN",
            entry_price=position.entry_price,
            quantity=position.quantity,
            leverage=position.effective_leverage,
            take_profit=position.take_profit_price,
            stop_loss=position.stop_price,
            opened_at=_iso_from_ms(position.entry_time_ms),
            strategy=STRATEGY_NAME,
            metadata=metadata,
        )
        opening = event_type == "FAST_MOMENTUM_OPEN"
        revision = None if opening else self._revisions.get(session_key)
        operation_id = (
            f"open:{position.position_id}" if opening
            else f"mark:{position.position_id}:{revision}"
        )
        self._revisions[session_key] = self._ledger.write_momentum_transition(
            record, event_type, operation_id=operation_id,
            payload=payload, expected_event_id=revision,
        )

    @staticmethod
    def _metadata_for_position(
        session_key: str,
        position: MomentumPosition,
        *,
        exit_reason: str | None = None,
        exit_time_ms: int | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "sessionKey": session_key,
            "marginUsd": position.margin_usd,
            "notionalUsd": position.notional_usd,
            "leverageCap": position.leverage_cap,
            "effectiveLeverage": position.effective_leverage,
            "feeRate": position.fee_rate,
            "entryFeeUsd": position.entry_fee_usd,
            "exitFeeUsd": position.exit_fee_usd,
            "score": position.score,
            "markPrice": position.mark_price,
            "grossPnlUsd": position.unrealized_gross_usd,
            "netPnlUsd": position.unrealized_net_usd,
        }
        if exit_reason is not None:
            payload["exitReason"] = exit_reason
        if exit_time_ms is not None:
            payload["exitTimeMs"] = exit_time_ms
        return payload

    def _restore_session(self, session_key: str) -> None:
        with self._lock:
            # Discard in-memory mutations before reading the committed source of truth.
            self._positions.pop(session_key, None)
            self._history.pop(session_key, None)
            self._markers.pop(session_key, None)
            self._revisions.pop(session_key, None)
            rows = self._ledger.momentum_snapshot(session_key)
            if sum(row["status"] == "OPEN" for row in rows) > 1:
                raise LedgerConflict("multiple legacy open positions require reconciliation")

            history: list[MomentumTrade] = []
            open_position: MomentumPosition | None = None
            markers: list[dict[str, Any]] = []

            for row in reversed(rows):
                metadata = row.get("metadata") or {}
                entry_time_ms = _ms_from_iso(row.get("opened_at"))
                if entry_time_ms is None:
                    continue
                leverage = float(row.get("leverage") or 1.0)
                markers.append(
                    {
                        "time": entry_time_ms // 1000,
                        "price": float(row["entry_price"]),
                        "kind": "BUY" if row["side"] == "LONG" else "SELL",
                        "label": f"MOM {row['side']} {leverage:.1f}x",
                    }
                )

                if row.get("status") == "OPEN" and open_position is None:
                    self._revisions[session_key] = int(row["event_revision"])
                    open_position = MomentumPosition(
                        position_id=str(row["position_id"]),
                        symbol=str(row["symbol"]),
                        side=str(row["side"]),
                        entry_time_ms=entry_time_ms,
                        entry_price=float(row["entry_price"]),
                        quantity=float(row["quantity"]),
                        notional_usd=float(metadata.get("notionalUsd") or 0.0),
                        margin_usd=float(metadata.get("marginUsd") or self._margin_usd),
                        leverage_cap=int(
                            metadata.get("leverageCap") or round(leverage)
                        ),
                        effective_leverage=float(
                            metadata.get("effectiveLeverage") or leverage
                        ),
                        stop_price=float(row.get("stop_loss") or 0.0),
                        take_profit_price=float(row.get("take_profit") or 0.0),
                        fee_rate=float(metadata.get("feeRate") or 0.0),
                        entry_fee_usd=float(metadata.get("entryFeeUsd") or 0.0),
                        score=int(metadata.get("score") or 0),
                        unrealized_gross_usd=float(
                            metadata.get("grossPnlUsd") or 0.0
                        ),
                        unrealized_net_usd=float(metadata.get("netPnlUsd") or 0.0),
                        mark_price=(
                            float(metadata["markPrice"])
                            if metadata.get("markPrice") is not None
                            else None
                        ),
                        exit_fee_usd=float(metadata.get("exitFeeUsd") or 0.0),
                    )
                    continue

                if row.get("status") != "CLOSED" or row.get("exit_price") is None:
                    continue
                exit_time_ms = _ms_from_iso(row.get("closed_at")) or int(
                    metadata.get("exitTimeMs") or 0
                )
                if exit_time_ms <= 0:
                    continue
                history.append(
                    MomentumTrade(
                        position_id=str(row["position_id"]),
                        symbol=str(row["symbol"]),
                        side=str(row["side"]),
                        entry_time_ms=entry_time_ms,
                        exit_time_ms=exit_time_ms,
                        entry_price=float(row["entry_price"]),
                        exit_price=float(row["exit_price"]),
                        quantity=float(row["quantity"]),
                        notional_usd=float(metadata.get("notionalUsd") or 0.0),
                        margin_usd=float(
                            metadata.get("marginUsd") or self._margin_usd
                        ),
                        effective_leverage=float(
                            metadata.get("effectiveLeverage") or leverage
                        ),
                        entry_fee_usd=float(metadata.get("entryFeeUsd") or 0.0),
                        exit_fee_usd=float(metadata.get("exitFeeUsd") or 0.0),
                        gross_pnl_usd=float(metadata.get("grossPnlUsd") or 0.0),
                        net_pnl_usd=float(row.get("realized_pnl") or 0.0),
                        exit_reason=str(
                            metadata.get("exitReason") or "RECOVERED_CLOSE"
                        ),
                        score=int(metadata.get("score") or 0),
                    )
                )
                markers.append(
                    {
                        "time": exit_time_ms // 1000,
                        "price": float(row["exit_price"]),
                        "kind": "EXIT",
                        "label": "MOM EXIT",
                    }
                )

            if open_position is not None:
                self._positions[session_key] = open_position
            if history:
                self._history[session_key] = history[-100:]
            if markers:
                self._markers[session_key] = markers[-200:]

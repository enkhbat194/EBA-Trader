from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest

from eba_trader.persistence import LedgerConflict, PositionRecord, TradeLedger

OPEN = "FAST_MOMENTUM_OPEN"
MARK = "FAST_MOMENTUM_MARK"
CLOSE = "FAST_MOMENTUM_CLOSE"


def position(pid="p1", session="s1"):
    return PositionRecord(
        position_id=pid, symbol="BTCUSDT", side="LONG", status="OPEN",
        entry_price=100.0, quantity=0.1, strategy="FAST_MOMENTUM",
        metadata={"sessionKey": session, "entrySignal": {"score": 7}},
    )


def write(ledger, record, event=OPEN, key="op1", revision=None):
    return ledger.write_momentum_transition(
        record, event, operation_id=key,
        payload={"sessionKey": record.metadata["sessionKey"]},
        expected_event_id=revision,
    )


def test_atomic_replay_and_reopen(tmp_path):
    ledger = TradeLedger(tmp_path / "ledger.db")
    rec = position()
    rev = write(ledger, rec)
    again = TradeLedger(ledger.path)
    assert write(again, rec) == rev
    assert len(again.list_events()) == 1
    assert again.get_position("p1")["status"] == "OPEN"
    with pytest.raises(LedgerConflict):
        write(again, replace(rec, quantity=0.2))


def test_rollback_when_event_insert_fails(tmp_path):
    import sqlite3

    ledger = TradeLedger(tmp_path / "ledger.db")
    with ledger._connection() as conn:
        conn.execute(
            "CREATE TRIGGER reject_event BEFORE INSERT ON events "
            "BEGIN SELECT RAISE(ABORT, 'injected'); END"
        )
    with pytest.raises(sqlite3.IntegrityError):
        write(ledger, position())
    assert ledger.list_positions() == []
    assert ledger.list_events() == []
    with ledger._connection() as conn:
        assert conn.execute("SELECT COUNT(*) FROM momentum_operations").fetchone()[0] == 0
        conn.execute("DROP TRIGGER reject_event")
    write(ledger, position())
    assert len(ledger.list_events()) == 1


def test_stale_mark_and_closed_position_cannot_be_overwritten(tmp_path):
    ledger = TradeLedger(tmp_path / "ledger.db")
    rec = position()
    rev = write(ledger, rec)
    updated = replace(rec, metadata={"sessionKey": "s1", "markPrice": 101})
    rev2 = write(ledger, updated, MARK, "mark1", rev)
    assert ledger.get_position("p1")["metadata"]["entrySignal"] == {"score": 7}
    with pytest.raises(LedgerConflict):
        write(ledger, updated, MARK, "stale", rev)
    closed = replace(updated, status="CLOSED", exit_price=102)
    close_rev = write(ledger, closed, CLOSE, "close1", rev2)
    assert write(ledger, closed, CLOSE, "close1", rev2) == close_rev
    with pytest.raises(LedgerConflict):
        write(ledger, updated, MARK, "after-close", close_rev)
    assert ledger.get_position("p1")["status"] == "CLOSED"
    assert len(ledger.list_events()) == 3
    write(ledger, position("p2"), key="open2")


@pytest.mark.parametrize("metadata", [{}, {"sessionKey": ""}, {"sessionKey": 3}, None])
def test_legacy_ambiguous_open_fails_closed(tmp_path, metadata):
    ledger = TradeLedger(tmp_path / "ledger.db")
    ledger.upsert_position(replace(position("legacy"), metadata=metadata))
    with pytest.raises(LedgerConflict):
        write(ledger, position())
    assert len(ledger.list_positions()) == 1
    assert ledger.list_events() == []


def test_concurrent_open_same_session(tmp_path):
    ledger = TradeLedger(tmp_path / "ledger.db")

    def attempt(index):
        try:
            write(TradeLedger(ledger.path), position(str(index)), key=str(index))
        except LedgerConflict:
            return False
        return True

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(attempt, range(2))) == [False, True]
    assert len(ledger.list_positions("OPEN")) == 1
    assert len(ledger.list_events()) == 1


def test_independent_sessions_and_legacy_revision(tmp_path):
    ledger = TradeLedger(tmp_path / "ledger.db")
    old = position("legacy", "s2")
    ledger.upsert_position(old)
    write(ledger, position())
    write(ledger, replace(old, status="CLOSED"), CLOSE, "legacy-close", 0)
    assert len(ledger.list_positions("OPEN")) == 1

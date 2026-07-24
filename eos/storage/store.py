"""SQLite state and append-only trace store (v2 §11.13, §15; D-013).

- `trace_events` is append-only, enforced by DB triggers (UPDATE/DELETE raise).
- `records` is a generic versioned store for entities (manifest, run, candidate, decisions, ...).
- `round_states` supports checkpoint / resume (latest state per run).
- Everything written passes through `redact()` first (REQ-SEC-010).
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from eos.schemas.evolution import RoundState
from eos.schemas.trace import TraceEvent

from .redaction import redact

_SCHEMA = """
CREATE TABLE IF NOT EXISTS trace_events (
    seq            INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id       TEXT NOT NULL,
    experiment_id  TEXT,
    run_id         TEXT,
    round_id       TEXT,
    status         TEXT,
    timestamp      TEXT,
    json           TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS trace_events_no_update
    BEFORE UPDATE ON trace_events
    BEGIN SELECT RAISE(ABORT, 'trace_events is append-only'); END;
CREATE TRIGGER IF NOT EXISTS trace_events_no_delete
    BEFORE DELETE ON trace_events
    BEGIN SELECT RAISE(ABORT, 'trace_events is append-only'); END;

CREATE TABLE IF NOT EXISTS records (
    seq         INTEGER PRIMARY KEY AUTOINCREMENT,
    kind        TEXT NOT NULL,
    record_id   TEXT NOT NULL,
    json        TEXT NOT NULL,
    created_at  TEXT
);
CREATE INDEX IF NOT EXISTS idx_records_kind_id ON records(kind, record_id);

CREATE TABLE IF NOT EXISTS round_states (
    seq         INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id      TEXT NOT NULL,
    round_index INTEGER NOT NULL,
    state       TEXT NOT NULL,
    json        TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_round_states_run ON round_states(run_id);
"""


class TraceStore:
    """A local SQLite state + trace store."""

    def __init__(self, path: str = ":memory:") -> None:
        self._conn = sqlite3.connect(path)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    # --- lifecycle ----------------------------------------------------------

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "TraceStore":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # --- trace (append-only) ------------------------------------------------

    def append_trace(self, event: TraceEvent) -> int:
        data = redact(event.model_dump(mode="json"))
        cur = self._conn.execute(
            "INSERT INTO trace_events(event_id, experiment_id, run_id, round_id, status, timestamp, json) "
            "VALUES (?,?,?,?,?,?,?)",
            (event.event_id, event.experiment_id, event.run_id, event.round_id,
             event.status, event.timestamp, json.dumps(data)),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def get_trace(self, event_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT json FROM trace_events WHERE event_id = ? ORDER BY seq DESC LIMIT 1", (event_id,)
        ).fetchone()
        return json.loads(row["json"]) if row else None

    def list_traces(self, run_id: str | None = None) -> list[dict[str, Any]]:
        if run_id is None:
            rows = self._conn.execute("SELECT json FROM trace_events ORDER BY seq").fetchall()
        else:
            rows = self._conn.execute(
                "SELECT json FROM trace_events WHERE run_id = ? ORDER BY seq", (run_id,)
            ).fetchall()
        return [json.loads(r["json"]) for r in rows]

    # --- generic records ----------------------------------------------------

    def put_record(self, kind: str, record_id: str, model: Any, created_at: str | None = None) -> int:
        payload = model.model_dump(mode="json") if hasattr(model, "model_dump") else model
        data = redact(payload)
        cur = self._conn.execute(
            "INSERT INTO records(kind, record_id, json, created_at) VALUES (?,?,?,?)",
            (kind, record_id, json.dumps(data), created_at),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def get_record(self, kind: str, record_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT json FROM records WHERE kind = ? AND record_id = ? ORDER BY seq DESC LIMIT 1",
            (kind, record_id),
        ).fetchone()
        return json.loads(row["json"]) if row else None

    # --- checkpoint / resume ------------------------------------------------

    def save_round_state(self, state: RoundState) -> int:
        data = redact(state.model_dump(mode="json"))
        cur = self._conn.execute(
            "INSERT INTO round_states(run_id, round_index, state, json) VALUES (?,?,?,?)",
            (state.run_id, state.round_index, state.state, json.dumps(data)),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def latest_checkpoint(self, run_id: str) -> RoundState | None:
        row = self._conn.execute(
            "SELECT json FROM round_states WHERE run_id = ? ORDER BY seq DESC LIMIT 1", (run_id,)
        ).fetchone()
        return RoundState.model_validate_json(row["json"]) if row else None

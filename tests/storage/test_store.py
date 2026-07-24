"""EOS-007: trace completeness, append-only enforcement, secret redaction, checkpoint retrieval."""

from __future__ import annotations

import sqlite3

import pytest

from eos.storage import TraceStore, contains_secret, redact
from eos.schemas import RoundState, TraceEvent

TRACE_REQUIRED_FIELDS = [
    "event_id", "experiment_id", "run_id", "round_id", "parent_event_ids", "provider",
    "model_id", "model_version", "model_fingerprint", "availability_snapshot_at",
    "prompt_version", "prompt_hash", "config_hash", "context_hash", "generation_parameters",
    "random_seed", "adapter_mode", "input_tokens", "output_tokens", "request_count",
    "retry_count", "latency", "monetary_cost", "quota_metadata", "candidate_hash",
    "policy_decision_ref", "lineage_ref", "status", "error", "timestamp",
]


def _event(**kw) -> TraceEvent:
    base = dict(event_id="ev1", experiment_id="exp1", run_id="run1", status="ok",
                timestamp="2026-07-24T00:00:00Z")
    base.update(kw)
    return TraceEvent(**base)


# --- completeness -----------------------------------------------------------

def test_trace_persists_all_required_fields():
    store = TraceStore()
    store.append_trace(_event(round_id="r0", provider="opencode", model_id="big-pickle",
                              input_tokens=10, output_tokens=5))
    got = store.get_trace("ev1")
    assert got is not None
    for field in TRACE_REQUIRED_FIELDS:
        assert field in got, f"missing trace field {field}"


def test_list_traces_by_run():
    store = TraceStore()
    store.append_trace(_event(event_id="a"))
    store.append_trace(_event(event_id="b"))
    assert len(store.list_traces("run1")) == 2


# --- append-only ------------------------------------------------------------

def test_trace_is_append_only_no_update():
    store = TraceStore()
    store.append_trace(_event())
    with pytest.raises(sqlite3.IntegrityError):
        store._conn.execute("UPDATE trace_events SET status = 'tampered'")


def test_trace_is_append_only_no_delete():
    store = TraceStore()
    store.append_trace(_event())
    with pytest.raises(sqlite3.IntegrityError):
        store._conn.execute("DELETE FROM trace_events")


# --- secret redaction -------------------------------------------------------

def test_redact_scrubs_secret_keys_and_values():
    scrubbed = redact({"authorization": "Bearer abc123", "note": "key sk-abcdef123456 leaked"})
    assert scrubbed["authorization"] == "***REDACTED***"
    assert "sk-abcdef123456" not in scrubbed["note"]


def test_trace_storage_redacts_secret_in_free_text():
    store = TraceStore()
    store.append_trace(_event(error="auth failed: Bearer supersecrettoken"))
    got = store.get_trace("ev1")
    assert not contains_secret(got["error"])


def test_put_record_redacts():
    store = TraceStore()
    store.put_record("misc", "m1", {"password": "hunter2", "ok": 1})
    rec = store.get_record("misc", "m1")
    assert rec["password"] == "***REDACTED***"
    assert rec["ok"] == 1


# --- checkpoint / resume ----------------------------------------------------

def test_latest_checkpoint_returns_most_recent_state():
    store = TraceStore()
    store.save_round_state(RoundState(run_id="run1", round_index=0, state="INIT_RUN", created_at="t0"))
    store.save_round_state(RoundState(run_id="run1", round_index=1, state="SELECT", created_at="t1"))
    cp = store.latest_checkpoint("run1")
    assert cp is not None
    assert cp.round_index == 1 and cp.state == "SELECT"


def test_latest_checkpoint_none_for_unknown_run():
    assert TraceStore().latest_checkpoint("nope") is None


def test_records_are_retrievable_roundtrip():
    from eos.schemas import BudgetProfile

    store = TraceStore()
    bp = BudgetProfile(profile_id="m", max_total_tokens=1, max_requests=1, max_wall_clock_seconds=1,
                       max_retries=0, max_rounds=1, max_population_size=1)
    store.put_record("budget", "m", bp)
    assert store.get_record("budget", "m")["profile_id"] == "m"

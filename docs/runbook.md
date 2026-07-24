# EOS Runbook

> Operational guide for the EOS MVP vertical slice (through EOS-012).

## Prerequisites
- Python **3.11+** (canonical runtime pinned to host CPython 3.11.9; DEC-003-1). No `python3` alias on this host — use `python`.
- Dependencies already present: `pydantic`, `pytest`, `pyyaml` (declared in `pyproject.toml`).

## Run the tests
```bash
python -m pytest tests        # full suite (199 tests)
```
Canonical invocation is `python -m pytest tests` (import mode `importlib`; DEC-004-2).

## Run the deterministic vertical-slice demo
```bash
python -m eos.cli demo --max-rounds 3
python -m eos.cli version
```
The demo resolves+seals a manifest, runs the multi-round orchestrator with the **Fake** model
adapter and a **non-executing Fake sandbox**, and prints the selected candidate + final answer.
It is fully deterministic and needs no network, credentials, or Docker.

## Programmatic use
```python
from eos.cli.demo import run_demo
final, store = run_demo(max_rounds=3)   # -> FinalResult, TraceStore
```
Checkpoint/resume:
```python
from eos.core import Orchestrator            # orch.run(..., max_rounds=1) then orch.resume(...)
```

## Running for REAL (live) — human-gated
The deterministic slice is complete, but a **real experiment** additionally requires human steps:

1. **Sandbox (real candidate execution)** — start Docker Desktop (the compliant backend:
   `--network none --read-only --memory --pids-limit`), or install a rootless sandbox tool
   (e.g. bubblewrap) in WSL2 Ubuntu. Without a trusted backend the runner Hard-Stops by design
   (never runs untrusted code in-process). See `docs/decisions.md` DEC-008-1.
2. **OpenCode Zen credentials** — set `OPENCODE_API_KEY` (and correct `OPENCODE_BASE_URL`).
   Free-only policy is default-deny; a non-free or unavailable provider Hard-Stops (no paid fallback).
   See DEC-006-1.

Then substitute a live `OpenCodeAdapter` + a Docker-backed `SandboxRunner` into the orchestrator.

## Safety invariants (never relaxed)
- Untrusted candidate code runs only in a trusted sandbox, else Hard-Stop (REQ-SEC-003/004).
- Sealed Holdout is never accessible to the runtime (REQ-EVAL-005/006/007).
- Budget hard limits stop the run (REQ-BUDGET-004); mutations pass only the default-deny Policy
  Engine (REQ-SEC-007); no secrets in the trace (REQ-SEC-010).
- Replay adapter is never used for a formal benchmark conclusion (REQ-DATA-009).

## Status
Vertical slice (EOS-012) complete. **Not** a validated benchmark: Phases 7–9 (baselines, offline
holdout, pilot/formal benchmark) are unstarted, so no claim is made about the EOS research hypothesis.

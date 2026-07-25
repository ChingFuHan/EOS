# EOS Runbook

> Operational guide for the EOS MVP vertical slice (through EOS-012).

## Prerequisites
- Python **3.11+** (`pyproject.toml` `requires-python = ">=3.11"`; canonical runtime pin recorded in
  DEC-003-1). All EOS code targets ≥3.11 with no version-specific features.
- Declared dependencies (`pyproject.toml`): runtime `pydantic>=2,<3`; dev/test extra `pytest>=8`,
  `pyyaml>=6`. Nothing else is required — stdlib-first (`merged §12`).

## Environment setup

### Ubuntu (verified 2026-07-25 — see ED-4)
Ubuntu 26.04 LTS, system CPython 3.14.4 (`/usr/bin/python3.14`). Project-local venv, never the
system interpreter:
```bash
cd /home/homelab/work/EOS
python3 -m venv .venv                              # .venv is git-ignored
.venv/bin/python -m pip install --upgrade pip setuptools wheel
.venv/bin/python -m pip install -e ".[dev]"        # project + dev/test extras
source .venv/bin/activate
```
Verify:
```bash
which python          # /home/homelab/work/EOS/.venv/bin/python
python --version      # Python 3.14.4
python -m pip --version
```
No `sudo apt install` was needed: `build-essential` 12.12ubuntu2.26.04.2 was already present and
every dependency resolved to a prebuilt `cp314` wheel (no source builds).

### Windows
Host CPython 3.11.9 with `pydantic`, `pytest`, `pyyaml` already present (DEC-003-1). No `python3`
alias on that host — use `python`.

## Run the tests
```bash
python -m pytest tests        # full suite (199 tests)
```
Canonical invocation is `python -m pytest tests` (import mode `importlib`; DEC-004-2).
Expected: **199 passed, 0 failed, 0 skipped, 0 xfail**, and no warnings summary. Any skip/xfail is a
regression. (Running with `-W default` additionally surfaces `ResourceWarning: unclosed database`
from storage tests — known test-hygiene debt, not a failure; see ED-4.)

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

1. **Sandbox (real candidate execution)** — the only *implemented* compliant backend is Docker
   (`eos/sandbox/backends/docker.py`: `--network none --read-only --memory --pids-limit`); the only
   other backend is the non-executing `FakeSandboxBackend`. Starting a Docker daemon is a human
   step. On the Ubuntu VM `/usr/bin/bwrap` and `/usr/bin/unshare` exist, but **EOS has no
   bubblewrap/unshare backend**, so their presence grants no execution capability today. Without a
   trusted backend the runner Hard-Stops by design (never runs untrusted code in-process). See
   `docs/decisions.md` DEC-008-1.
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

# EOS Decision Log

> **Task Card**: EOS-002 (created); updated by every subsequent card (standing goal rule 6).
> **Baseline**: `EOS_MVP_Engineering_Plan_v2.md`
> **Purpose**: Single append-only record of design decisions. Two sources: **D-###** = decisions already fixed in v2 §2; **ED-#** / **DEC-###-#** = decisions made during implementation (environment and per-task).

## Conventions
- Status: **Adopted** (in force), **Deferred** (pending a later card / human input), **Superseded** (replaced — link the replacement).
- Do not delete entries; supersede them.

---

## 1. Plan Decisions (v2 §2) — Adopted

| ID | Decision | Status |
|---|---|:--:|
| D-001 | MVP handles only Python pure-function coding tasks. | Adopted |
| D-002 | Phase-1 primary model is `opencode/big-pickle`. | Adopted |
| D-003 | Phase 1 allows Worker, Critic, In-loop Judge to share one model. | Adopted |
| D-004 | Multiple instances of one model are not true model diversity. | Adopted |
| D-005 | The evolution individual is `ExecutionStrategy`. | Adopted |
| D-006 | MVP does Task-level Evolution only. | Adopted |
| D-007 | Cross-task history is offline-only; it does not auto-modify the next run. | Adopted |
| D-008 | The Deterministic Evaluator is the primary selection basis. | Adopted |
| D-009 | In-loop Judge and Offline Evaluator are fully isolated. | Adopted |
| D-010 | Sealed Holdout Tests must not be read or executed during evolution. | Adopted |
| D-011 | Mutations may be proposed only by an LLM and approved by the deterministic Policy Engine. | Adopted |
| D-012 | MVP uses synchronous / sequential execution. | Adopted |
| D-013 | SQLite is the local state and Trace Store. | Adopted |
| D-014 | No arbitrary user-supplied shell `test_command`. | Adopted |
| D-015 | An AST check is not a security sandbox. | Adopted |
| D-016 | Untrusted code runs only in a Linux VM or container sandbox. | Adopted |
| D-017 | If Big Pickle is unavailable or no longer free, Hard Stop. | Adopted |
| D-018 | A formal benchmark must use the Live Adapter; Replay is for test/regression only. | Adopted |

---

## 2. Environment Decisions (from EOS-001 gap analysis)

### ED-1 — Python canonical runtime — **Superseded by DEC-003-1**
- **Original framing**: treated the "Python 3.12+" line as a Plan requirement and marked it a blocking prerequisite.
- **Why superseded**: standing goal rule 1 makes `EOS_MVP_Engineering_Plan_v2.md` the **sole** valid baseline. v2 requires only a *"Fixed Python version"* (§11.6) and runtime-version detection into the manifest (§6.2/§6.3) — it never names 3.12. The "3.12+" figure is from the non-baseline `eos_mvp_prompt_merged_big_pickle.md §12`. The conflict is therefore reasonably eliminable in favour of the baseline, and does not require installing system software. See **DEC-003-1**.

### ED-2 — Sandbox host preference — **Adopted (validation deferred to EOS-008)**
- **Decision**: Docker CLI is installed but the Docker Desktop daemon is not running; WSL2 Ubuntu is running and is the designated **primary Linux sandbox host** for the MVP. Whether to enable a Docker backend is deferred to EOS-008.
- **Rationale**: D-016 requires a Linux sandbox; WSL2 Ubuntu already provides one without starting Docker. "Docker installed" ≠ "Docker sandbox available".
- **Constraint**: enabling/modifying Docker or WSL system state is a human step (goal rule 17).

### ED-3 — No scope creep in inventory/requirements cards — **Adopted**
- **Decision**: EOS-001 and EOS-002 create only documentation. No source code, `pyproject.toml`, tests, or config; no relaxation of Sandbox/security/Budget/Holdout/free-only rules.
- **Rationale**: goal rules 6–16; one card at a time.

### ED-4 — Ubuntu development environment = project-local `.venv` on CPython 3.14.4 — **Adopted (record of a verified environment; does not re-pin the canonical runtime)**
- **Decision**: On the Ubuntu VM, EOS is developed and tested inside a project-local virtual environment `/home/homelab/work/EOS/.venv`, built from the system interpreter `/usr/bin/python3.14` (CPython **3.14.4**) via `python3 -m venv .venv`. Project + dev extras are installed with `pip install -e ".[dev]"`. The system interpreter is never used to install project dependencies and is left untouched.
- **Procedure note**: the `.venv` was found already present and empty (`pip freeze` returned nothing; `pyvenv.cfg` recorded `command = /usr/bin/python3 -m venv …`, i.e. the same construction the runbook documents), so it was **reused, not recreated**. No Python 3.12 was installed and no `.venv` was deleted.
- **Verified environment** (2026-07-25, all command-backed):
  - OS `Ubuntu 26.04 LTS (Resolute Raccoon)`, kernel `7.0.0-28-generic`, x86_64; glibc 2.43; gcc 15.2.0; `build-essential 12.12ubuntu2.26.04.2` already installed.
  - `.venv` interpreter CPython 3.14.4 (`GCC 15.2.0`), pip 26.1.2, setuptools 83.0.0, wheel 0.47.0.
  - Resolved dependency set: `pydantic 2.13.4`, `pydantic-core 2.46.4`, `annotated-types 0.8.0`, `typing-extensions 4.16.0`, `typing-inspection 0.4.2`, `pytest 9.1.1`, `pluggy 1.6.0`, `iniconfig 2.3.0`, `pygments 2.20.0`, `packaging 26.2`, `pyyaml 6.0.3`, plus `eos 0.0.0` (editable). Every wheel was a prebuilt `cp314` artifact — no source builds, no `apt install` required.
  - `python -m pytest tests` → **199 passed, 0 failed, 0 skipped, 0 xfail** in ~0.3 s. `python -m eos.cli version` and `python -m eos.cli demo --max-rounds 3` both succeed. `git diff --check` clean; `git status --short` empty.
- **Rationale**: v2 §11.6 "Fixed Python version" + reproducibility (G-04). An isolated `.venv` removes the ambient-global-packages reproducibility risk called out in G-04. No dependency was added, removed, or version-relaxed; no test was skipped, xfailed, or had its expectation changed; no EOS source was modified. `pyproject.toml` already allows this interpreter (`requires-python = ">=3.11"`), so **no downgrade to Python 3.12 was needed** and none was performed.
- **Relation to DEC-003-1**: DEC-003-1 pins the *canonical* orchestrator runtime to host CPython 3.11.9 (Windows), where the suite also passes (199 tests). ED-4 does **not** supersede it — it records a second, independently verified interpreter. The suite is therefore green on both 3.11.9 and 3.14.4. Whether to re-pin the canonical runtime to 3.14 (or to standardise both hosts on one version) is a **human decision** and remains open; DEC-003-1 stays in force until then.
- **Known non-failing observation**: running the suite with `-W default` surfaces `ResourceWarning: unclosed database` from `sqlite3.Connection` objects in storage tests. Under the canonical invocation (default warning filters) zero warnings are emitted and all 199 tests pass. Recorded as test-hygiene debt only; no code was changed for it.
- **Constraint**: creating/removing system interpreters or starting Docker remains a human step (goal rule 17). Neither was done.

---

## 3. Per-Task Decisions

### DEC-002-1 — Requirement ID scheme — **Adopted**
- **Decision**: Requirements use stable `REQ-<CATEGORY>-<NNN>` IDs in five categories (EVO, EVAL, SEC, BUDGET, DATA), never renumbered, retired via strikethrough. Hard (non-relaxable) requirements are flagged 🔒.
- **Rationale**: v2 §21 Phase 0 acceptance — "Requirements use stable IDs, not volatile section references." Minimal, testable (uniqueness check), reversible, no new dependency (goal rule 16).
- **Alternatives rejected**: per-section numbering (volatile); a single flat list (poor traceability).

### DEC-003-1 — Canonical Python runtime = CPython 3.11.9 (host) — **Adopted (reversible; human may override)**
- **Decision**: The MVP's canonical orchestrator runtime is the **host CPython 3.11.9** (Windows). It is *pinned and recorded* here, satisfying v2 §11.6 "Fixed Python version". All EOS orchestrator code targets **Python ≥ 3.11** (no 3.12-only syntax/stdlib), so it runs unchanged if a 3.12+ interpreter is adopted later.
- **Rationale**: (1) v2 is the sole baseline (goal rule 1) and does not require 3.12+. (2) Host 3.11.9 already has pydantic 2.12.3, pytest 9.0.2, pyyaml 6.0.2 — **no install needed** (goal rules 10, 17 respected). (3) WSL2 Ubuntu's Python is 3.10.12 with no pydantic — a *worse* option. (4) Minimal, testable, reversible, no new dependency (goal rule 16).
- **Scope note**: this pins only the *orchestrator* runtime. The *sandbox* container Python (candidate execution, EOS-008) is fixed separately in that card and is independent of this choice.
- **Reversibility / override**: if a human requires 3.12+, install it and re-pin here; because code targets ≥3.11 there is no rework. Verification commands: `python --version` → 3.11.9; `python -c "import pydantic,pytest,yaml"`.
- **Supersedes**: ED-1.

### DEC-003-2 — Minimal project scaffolding at EOS-003 — **Adopted**
- **Decision**: Introduce a minimal `pyproject.toml` (declares the `eos` package, `requires-python = ">=3.11"`, pydantic dependency, and pytest config) plus `.gitignore` and package `__init__.py` files. No build backend beyond setuptools; no new third-party dependency beyond pydantic (already permitted, `merged §12`).
- **Rationale**: EOS-003 schemas must be importable and testable; G-02 scheduled `pyproject.toml` for project init immediately preceding EOS-003. Minimal, reversible, default-deny on dependencies (goal rule 16).
- **Alternatives rejected**: no packaging (fragile imports); Poetry/PDM/hatch (extra tooling, unnecessary).

### DEC-004-1 — Sandbox container Python = 3.11 — **Adopted**
- **Decision**: The trusted runner `python_pytest_pure_function_v1` fixes its sandbox/container Python to **3.11**, matching the orchestrator (DEC-003-1). Recorded in `config/runner_registry.yaml`.
- **Rationale**: DEC-003-1's scope note leaves the sandbox Python to be fixed per-runner; aligning to 3.11 keeps one runtime story. Independent of the orchestrator pin and re-pinnable when EOS-008 validates the backend.

### DEC-004-2 — pytest import mode = importlib — **Adopted**
- **Decision**: pytest runs with `--import-mode=importlib` and `pythonpath=["."]`; test classes are disabled (`python_classes` set to an unmatched prefix) because pydantic models named `Test*` (`TestRunnerSpec`, `TestSuiteSpec`) otherwise trip pytest's class-collection heuristic.
- **Rationale**: two test files legitimately share the basename `test_registry.py`; prepend mode collided on the top-level module name. importlib mode resolves it without `__init__.py` files. Canonical invocation: `python -m pytest tests`. Minimal, reversible.

### DEC-005-1 — Adapter request shape = OpenAI-compatible messages — **Adopted**
- **Decision**: `ModelRequest` uses an OpenAI-compatible `messages: list[Message(role, content)]` shape; `request_hash()` excludes `request_id` so replay is deterministic across differing call ids. Only a Live adapter is `FORMAL_BENCHMARK_CAPABLE` (fake/stub/replay are not).
- **Rationale**: v2 §11.4 / `merged §12` require an abstract OpenAI-compatible adapter not bound to one provider; deterministic replay needs an id-independent hash (REQ-DATA-009). Minimal, reversible.

### DEC-006-1 — Injectable transport + default-deny free-only — **Adopted**
- **Decision**: `OpenCodeAdapter` takes an injectable `transport` (default: stdlib `urllib`, no new dependency); all resolver/adapter tests use a fake transport so no network or credentials are touched. Free-only is **default-deny**: `check_free_only` verifies free ONLY on positive zero-cost evidence; undeterminable pricing ⇒ not verified ⇒ resolver `HardStop`.
- **Rationale**: v2 §8 "do not assume Big Pickle is permanently free" + D-017; goal rule 17 keeps live network/credentials a human step while the code + tests complete now. Minimal, reversible, no new dependency (rule 16).
- **Live gate**: an actual live probe/run needs `OPENCODE_API_KEY` (+ correct `OPENCODE_BASE_URL`). Recorded as an open human step; does not block EOS-006 code/test completion.

### DEC-007-1 — Append-only trace via DB triggers + defense-in-depth redaction — **Adopted**
- **Decision**: `trace_events` append-only is enforced by SQLite `BEFORE UPDATE/DELETE` triggers (RAISE ABORT), not just by convention. A generic `records` table stores entities; `round_states` supports checkpoint/resume. All writes pass through `redact()` which scrubs secret keys and secret-looking values (bearer/sk- tokens).
- **Rationale**: D-013 (SQLite), v2 §15 append-only + no secrets (REQ-DATA-006/007, REQ-SEC-010). DB-level enforcement is stronger than app-level. Minimal, stdlib-only (`sqlite3`), reversible.

### DEC-008-1 — Sandbox backend strategy — **Adopted (real execution human-gated)**
- **Decision**: The compliant execution backend is **Docker** (`--network none --read-only --memory --memory-swap --cpus --pids-limit --tmpfs /work`, fixed image `python:3.11-slim`, wall-clock timeout). A **non-executing `FakeSandboxBackend`** (`FORMAL_EXECUTION_CAPABLE=False`) is provided purely as a test double for deterministic pipeline tests — it runs no candidate code. When no trusted backend is available, `SandboxRunner.run_candidate` raises `SandboxUnavailableError` (Hard Stop) rather than executing untrusted Python (REQ-SEC-004); an AST guard is never presented as a sandbox (D-015).
- **Environment reality**: Docker daemon is **down** (probed). Rootless WSL2 Ubuntu `unshare -Urn` works (no-network) with `prlimit`/`timeout` present, but rootless read-only-root is not cleanly achievable without fragile mount tricks, and no `bwrap`/`nsjail` is installed. To avoid shipping a subtly-wrong "sandbox" (which would violate goal rule 12 / D-015), **real untrusted-code execution is gated on a human step**: start Docker Desktop (preferred), or install a rootless sandbox tool (e.g. bubblewrap) in WSL2 Ubuntu.
- **Consequence**: EOS-008 code + tests complete now (Hard-Stop, allowlist, non-executing fake, compliant Docker arg profile). The behavioral isolation tests (actual network-block / timeout / memory-kill) and any **real** experiment run are verified only once a trusted backend is enabled — a documented gate, not a silent relaxation. Deterministic downstream cards (EOS-009…012) use the Fake backend and execute no untrusted code.
- **Rationale**: goal rules 12 (no sandbox relaxation) & 17 (Docker/WSL/system changes are human steps); D-015/D-016; minimal, reversible.

### DEC-009-1 — Private feedback is summary-only by construction — **Adopted**
- **Decision**: The deterministic evaluator builds `PrivateTestResult` from parsed counts + coarse `FailureCategory` (derived from generic markers only) + resource violations. It never references the private suite source in the returned object; `PrivateTestResult` has no field capable of holding source/assertions (REQ-EVAL-003/004). The worker request is built strictly from requirement + public examples (context policy), never private/holdout.
- **Rationale**: v2 §5.2 limited feedback; leak-proofness is enforced structurally (no field) and tested (secret marker absent from the serialized result). Minimal, reversible.

### DEC-010-1 — Blind judge anonymization + score-dropping — **Adopted**
- **Decision**: The judge only ever receives `AnonymizedCandidate` (label + code + count summaries) — a type with no id/provider/identity fields. Order is shuffled with a seeded `random.Random` (deterministic per seed). `parse_judge_result` filters the model output to an allowlist of keys, dropping any `score`/aggregate; `JudgeResult` has no score field.
- **Rationale**: v2 §11.8 / §13 — anonymized, order-randomized, no provider/identity, no single aggregate score (REQ-EVAL-009/010). Structural + seeded-deterministic; minimal, reversible.

### DEC-011-1 — Fixed selection + Policy-Engine-only mutation — **Adopted**
- **Decision**: `select()` implements the exact 7-step algorithm (v2 §10) with an all-failed fallback (keep fewest-failures, 2 children); diversity is used only for the survivor tie-break (never overriding correctness). `apply_mutation` touches exactly one allowlisted genome field and sets only the child's own identity/lineage. The `PolicyEngine` is the sole approver, default-deny, and is the only path that calls `apply_mutation`.
- **Rationale**: REQ-EVO-006/008/009/010, REQ-SEC-006/007; v2 §10, §10.1, §11.10. Protected/system fields are structurally unreachable by a mutation (not genome fields) and additionally denied by the engine (tested via `model_construct` bypass). Minimal, deterministic, reversible.

### DEC-012-1 — Orchestrator wiring & deterministic vertical slice — **Adopted**
- **Decision**: The orchestrator drives Worker → Deterministic Evaluator → Selection → Policy-gated Mutation → next Population → Final Synthesizer under a Budget Guard + State Machine, persisting trace + checkpoints to SQLite. Selection uses **deterministic evidence as the primary basis** (D-008); the Blind Judge is supplementary and **not wired into the minimal slice** (kept available for later tuning). Checkpoints store the *next* population so `resume()` continues deterministically. The demo/E2E slice runs in Fake/Replay mode with a non-executing sandbox (no untrusted code executed) and uses the `large_v1` budget for headroom.
- **Rationale**: v2 §10/§11/§16/§17; EOS-012 acceptance is a deterministic Replay-mode slice + Live opt-in. Judge omission is consistent with D-008 (deterministic is primary) and avoids nondeterminism in the MVP slice; it can be added without changing the contract. Minimal, deterministic, reversible.
- **Live opt-in**: substitute a live `OpenCodeAdapter` (creds) + a real sandbox backend (Docker) to run for real — the human gates in `gap_analysis.md §7`.

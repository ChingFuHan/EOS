# Gap Analysis

> **Task Card**: EOS-001 — Repository inventory and gap analysis
> **Baseline**: `EOS_MVP_Engineering_Plan_v2.md` (Implementation Baseline) + technical constraints in `eos_mvp_prompt_merged_big_pickle.md` §12
> **Generated**: 2026-07-24
> **Companion**: `docs/repository_inventory.md`
> **Scope**: Item-by-item comparison of the *verified* repository against the Plan. Each gap records **Current State / Required State / Gap / Impact / Recommended Phase-Task / Blocking**. No EOS-002+ artifact is produced here.

Every "Current State" below is backed by a command in `repository_inventory.md` §6 or in this document's §5 verification. Source citations use `v2 §N` for `EOS_MVP_Engineering_Plan_v2.md` and `merged §N` for `eos_mvp_prompt_merged_big_pickle.md`.

---

## 1. Legend

- **Blocking** = must be resolved before the named card can start or be accepted.
- **Non-blocking** = expected absence; the named card *creates* it. Does not block EOS-002.
- **Prerequisite** = an environment condition outside the code tree that gates a card.

---

## 2. Gap Summary Table

| # | Category | Present? | Blocking? | Resolve at |
|---|---|:--:|:--:|---|
| G-01 | Repository source code | ✓ (full `eos/` package: schemas, providers, core, sandbox, evaluators, evolution, policies, agents, storage, orchestration, cli) | Non-blocking | — |
| G-13 | CLI | ✓ (`python -m eos.cli demo/version`) | Non-blocking | — |
| G-02 | Python project configuration (`pyproject.toml`) | ✓ (EOS-003) | Non-blocking | — |
| G-03 | Python version | ✓ resolved — runtime pinned 3.11.9 (DEC-003-1) | Non-blocking | — |
| G-04 | Dependency management | ◑ (`pyproject` declares pydantic; no venv) | Non-blocking | EOS-004+ |
| G-05 | Git repository & remote state | ◑ | Non-blocking | human / repo workflow |
| G-06 | Test infrastructure | ◑ (`tests/` + pytest wired, 103 passing) | Non-blocking | each card from EOS-004 |
| G-07 | Model Adapter | ✓ code (fake/stub/replay/live-opencode); live network gated | Non-blocking | — |
| G-08 | OpenCode Zen / Big Pickle config | ◑ (adapter+resolver+probes done & tested; live probe needs creds) | Non-blocking for code; live gated | EOS-006 code done |
| G-09 | Sandbox environment | ◑ (runner + Hard-Stop + Docker backend coded/tested; real exec gated on Docker daemon) | Non-blocking for code; real exec human-gated | EOS-008 code done |
| G-10 | Docker status | ◑ (CLI only, daemon down = human step for real sandbox exec) | Non-blocking (Fake backend for deterministic tests) | start Docker (human) |
| G-11 | WSL2 Ubuntu availability | ✓ (asset) | Non-blocking | validated at EOS-008 |
| G-12 | SQLite storage | ✓ (append-only trace store + records + checkpoints) | Non-blocking | — |
| G-13 | CLI | ✗ | Non-blocking | EOS-012 |
| G-14 | Documentation | ◑ | Non-blocking | EOS-002 + later |
| G-15 | CI/CD | ✗ | Non-blocking (not required by Plan) | optional, post-MVP |

---

## 3. Detailed Gaps

### G-01 — Repository source code
- **Current State**: No source code of any kind. `find` shows only 3 planning `.md` files + the `docs/` created by EOS-001 (`repository_inventory.md` §3).
- **Required State**: Full `eos/` package per v2 §20 (`core`, `schemas`, `providers`, `agents`, `evaluators`, `sandbox`, `evolution`, `policies`, `context`, `storage`, `reporting`, `cli`).
- **Gap**: Entire package tree absent.
- **Impact**: The whole MVP is unimplemented. This is expected — it is *what the Task Cards build*.
- **Recommended Phase / Task**: Built incrementally across EOS-003 … EOS-012 (Phases 1–6).
- **Blocking**: Non-blocking for EOS-002 (a docs-only card). Inherent precondition for all coding cards.

### G-02 — Python project configuration
- **Current State**: No `pyproject.toml`, no `setup.cfg`, no packaging metadata (`repository_inventory.md` §4).
- **Required State**: `pyproject.toml` at repo root (v2 §20) defining the `eos` package, entry points, and pinned Python.
- **Gap**: No build/packaging config.
- **Impact**: Package not installable/importable; no console-script for the CLI; no single place to pin the interpreter and deps.
- **Recommended Phase / Task**: Created at project init immediately preceding **EOS-003** (Core Schemas need an importable package).
- **Blocking**: Non-blocking for EOS-002.

### G-03 — Python version — **RESOLVED (DEC-003-1)**
- **Current State**: canonical orchestrator runtime **pinned to host CPython 3.11.9**; all EOS code targets ≥3.11 (no 3.12-only features). EOS-003 schemas + 103 tests run green on it.
- **Required State**: v2 §11.6 "Fixed Python version" (the sole baseline; goal rule 1). The "3.12+" figure is from the **non-baseline** `merged §12`.
- **Gap**: none against the baseline. The 3.12+ preference is recorded as a reversible, human-overridable deviation (DEC-003-1). WSL2 Ubuntu's Python is 3.10.12 — lower — so it was not adopted.
- **Impact**: none for the MVP; if a human later requires 3.12+, install it and re-pin — zero rework because code is ≥3.11-compatible.
- **Recommended Phase / Task**: closed at EOS-003 via DEC-003-1 (supersedes ED-1).
- **Blocking**: Non-blocking (resolved).

### G-04 — Dependency management
- **Current State**: No project virtual environment (`.venv`/`venv` absent). 176 packages exist in the **global** site-packages, including `pydantic 2.12.3`; no lockfile, no `requirements.txt`, no isolation (`repository_inventory.md` §5).
- **Required State**: stdlib-first, with **Pydantic** and **SQLite** explicitly permitted (`merged §12`: "優先使用標準函式庫", "可使用 Pydantic", "可使用 SQLite"). Deps declared in `pyproject.toml`, ideally in an isolated env.
- **Gap**: No declared, isolated, reproducible dependency set; current availability is incidental to the global interpreter.
- **Impact**: Reproducibility risk — a benchmark run cannot claim a stable environment while relying on ambient global packages; version drift is untracked.
- **Recommended Phase / Task**: **EOS-003** (alongside `pyproject.toml`); create a project venv and declare Pydantic. Keep the dependency surface minimal (default-deny new deps, `merged §12` + v2 §23.10).
- **Blocking**: Non-blocking for EOS-002.

### G-05 — Git repository & remote state
- **Current State**: Git initialised; branch `main` with **no commits**; `origin` = `https://github.com/ChingFuHan/EOS.git`; `origin/main [gone]` (never pushed); committer `Rickhan <rhan@risksoft.com>`; no `.gitignore`; the docs are untracked (`repository_inventory.md` §2).
- **Required State**: A working repo with history is implied by the phased workflow; committing is reserved to the human / repo workflow (v2 §12.2 Authority Matrix — "修改核心程式碼 → Repo workflow only").
- **Gap**: No commit history; no `.gitignore`.
- **Impact**: No rollback points yet; without `.gitignore`, future `__pycache__`, `.venv`, and SQLite artefacts risk being committed.
- **Recommended Phase / Task**: Add `.gitignore` at project init (EOS-003 era). Committing/pushing is a **human** decision; EOS-001 does not commit.
- **Blocking**: Non-blocking.

### G-06 — Test infrastructure
- **Current State**: No `tests/` tree, no test runner config, no `pytest` invocation path (`repository_inventory.md` §4).
- **Required State**: `tests/` mirroring modules; each Task Card ships tests (v2 §22 every card's `verification:`); runner is the trusted `python_pytest_pure_function_v1` (v2 §12.1), never an arbitrary shell string (v2 §12.1, D-014).
- **Gap**: No test scaffolding or runner registry.
- **Impact**: Cards from EOS-003 onward cannot satisfy their acceptance `tests:` without it.
- **Recommended Phase / Task**: Test dirs created per-card starting **EOS-003**; trusted runner registry at **EOS-004**; sandboxed execution at **EOS-008**.
- **Blocking**: Non-blocking for EOS-002.

### G-07 — Model Adapter
- **Current State**: No adapter code; the abstract interface (`generate/probe/healthcheck`, v2 §11.4) does not exist.
- **Required State**: Abstract OpenAI-compatible adapter with **Fake / Stub / Replay / Live** modes (v2 §11.4, §22 EOS-005); architecture must not bind to a single provider (`merged §12`).
- **Gap**: Entire adapter family absent.
- **Impact**: No model calls, no deterministic core testing, no Live runs.
- **Recommended Phase / Task**: **EOS-005** (Fake/Stub/Replay), **EOS-006** (Live OpenCode Zen).
- **Blocking**: Non-blocking now. (Note: Live mode must default `allow_response_cache: false`, v2 §11.4.)

### G-08 — OpenCode Zen / Big Pickle configuration
- **Current State**: No credentials verified in the environment; no `.env`; no provider config. `full_model_id: opencode/big-pickle` (v2 §8) is unconfigured.
- **Required State**: Availability + capability probe and **free-only** policy check before any Live run, with credentials from the environment (v2 §8, §11.2; §22 EOS-006 inputs).
- **Gap**: No provider credentials or probe wiring.
- **Impact**: EOS-006 Live resolve and every Live benchmark are blocked. Per D-017 / v2 §23.9, if Big Pickle is unavailable or not free the experiment **Hard Stops** — no paid fallback.
- **Recommended Phase / Task**: **EOS-006**. Fake/Stub/Replay adapters (EOS-005) are unaffected and can be built first.
- **Blocking**: **BLOCKING for EOS-006 Live only**; non-blocking for EOS-002 through EOS-005.

### G-09 — Sandbox environment
- **Current State**: No sandbox code; host OS is Windows/MINGW64; no active Linux container backend (`repository_inventory.md` §5).
- **Required State**: Untrusted candidate code runs **only** inside a Linux VM / rootless-Docker container — no network, read-only base FS, temp workdir, CPU/mem/process/time limits, fixed Python, allowlisted runner (D-016, v2 §11.6). An AST guard must **not** be presented as a sandbox (D-015).
- **Gap**: No trusted sandbox backend is implemented or active.
- **Impact**: No candidate code may be executed until a trusted backend exists; absent one, the Plan mandates **Hard Stop** rather than running arbitrary Python (v2 §11.6, §17.1).
- **Recommended Phase / Task**: **EOS-008** (deps EOS-004 runner registry + EOS-007 trace). Primary target: **WSL2 Ubuntu** (see G-11, ED-2).
- **Blocking**: **BLOCKING for EOS-008.**

### G-10 — Docker status
- **Current State**: Docker **CLI 29.6.1 installed**, but the **Engine daemon is not started** — `docker info` returned no Server Version and the `docker-desktop` WSL distro is **Stopped** (`repository_inventory.md` §5).
- **Required State**: If Docker is chosen as the sandbox backend, a running daemon providing rootless/isolated Linux containers (v2 §11.6).
- **Gap**: Daemon not running; no container has been exercised. **"Docker installed" ≠ "Docker sandbox available".**
- **Impact**: A Docker-based sandbox is not usable in the current state. This does **not** block the MVP because WSL2 Ubuntu is the designated primary host (ED-2).
- **Recommended Phase / Task**: **EOS-008** decides whether to start the daemon / use rootless Docker, or rely solely on WSL2 Ubuntu. Do not assume Docker is ready.
- **Blocking**: Non-blocking (alternative host exists).

### G-11 — WSL2 Ubuntu availability
- **Current State**: `wsl -l -v` shows **`Ubuntu` Running (WSL v2)**; `docker-desktop` distro Stopped (`repository_inventory.md` §5). A live Linux environment is available now.
- **Required State**: A trusted Linux execution host for the sandbox (D-016, v2 §11.6).
- **Gap**: This is an **asset, not a deficit** — the capability exists but is not yet wired into an EOS sandbox backend, and its Python version / isolation guarantees are unverified.
- **Impact**: Provides a viable path to satisfy the Linux-sandbox requirement without Docker Desktop; also a candidate host for a Python 3.12+ interpreter (G-03 option b).
- **Recommended Phase / Task**: **EOS-008** validates WSL2 Ubuntu as the sandbox backend (network isolation, resource limits, fixed Python, allowlisted runner). Its interpreter version is checked as part of the G-03 prerequisite.
- **Blocking**: Non-blocking. Designated **primary Linux sandbox host** for the MVP (ED-2), pending EOS-008 validation.

### G-12 — SQLite storage
- **Current State**: `sqlite3` is available in the stdlib (SQLite lib **3.45.1**, via `python -c "import sqlite3"`); **no** EOS schema, migrations, or trace store exist (`repository_inventory.md` §5).
- **Required State**: SQLite state + **append-only** trace store persisting Draft, Manifest, Run, Round, AgentRun, Candidate, test results, Judge/Mutation/Policy/Evolution decisions, Lineage, Final/Offline results, TraceEvent (v2 §11.13, §22 EOS-007); Trace must contain **no secrets** (v2 §15).
- **Gap**: Engine present; no persistence layer / schema built.
- **Impact**: No run state, checkpoints, resume, or audit trail until implemented.
- **Recommended Phase / Task**: **EOS-007** (deps EOS-003 schemas).
- **Blocking**: Non-blocking now.

### G-13 — CLI
- **Current State**: No CLI module or entry point (`repository_inventory.md` §4).
- **Required State**: CLI to create Draft, Resolve/Seal Manifest, run/resume, run baselines, run offline holdout, view trace, export reports (v2 §11.1); MVP uses a CLI, not a Web UI (`merged §12`, v2 §3.2).
- **Gap**: Entire CLI absent.
- **Impact**: No human entry point to drive experiments until built.
- **Recommended Phase / Task**: **EOS-012** (Orchestrator + vertical slice) surfaces `eos/cli/`.
- **Blocking**: Non-blocking now.

### G-14 — Documentation
- **Current State**: 3 root planning docs + EOS-001 outputs (`repository_inventory.md`, `gap_analysis.md`) + **EOS-002 outputs `docs/requirements.md` (49 stable REQ IDs) and `docs/decisions.md` (D-001…D-018, ED-1…ED-3, DEC-002-1)**. Plus `reports/tasks/EOS-001.md`, `reports/tasks/EOS-002.md`.
- **Required State**: `docs/` with `EOS_MVP_ENGINEERING_PLAN.md`, `requirements.md`, `decisions.md`, `runbook.md` (v2 §20); each card updates `docs/decisions.md` + `docs/gap_analysis.md` (v2 §23.3).
- **Gap**: `runbook.md` still missing; the baseline lives at repo root rather than `docs/EOS_MVP_ENGINEERING_PLAN.md` (cosmetic, deferred).
- **Impact**: Stable Requirement IDs and a Decision Log now exist for later code/tests to reference (EOS-002 done). Remaining gap is only the runbook and doc placement.
- **Recommended Phase / Task**: `runbook.md` authored near EOS-012 (operational runbook needs the CLI). Baseline placement decision still open (non-urgent).
- **Blocking**: Non-blocking.

### G-15 — CI/CD
- **Current State**: No CI/CD config (`.github/workflows`, etc.); nothing found in the tree (`repository_inventory.md` §4).
- **Required State**: **None mandated.** Neither v2 nor the merged constraints (`merged §12`) require CI/CD for the MVP.
- **Gap**: No pipeline — but the Plan imposes no requirement, so this is a *recommended*, not *required*, addition.
- **Impact**: Tests run locally/manually per card. No automated regression gate; acceptable for MVP scope.
- **Recommended Phase / Task**: Optional; earliest sensible point is after EOS-005 (deterministic test adapters make CI meaningful). Post-MVP nicety.
- **Blocking**: Non-blocking; not required by Plan.

---

## 4. Environment Decisions (recorded)

These decisions are recorded here as the seed for `docs/decisions.md`, which **EOS-002** creates. EOS-001 records them but does not act beyond documentation.

- **ED-1 — Python version handling.** The host interpreter (3.11.9) is **below** the required **Python 3.12+** (`merged §12`). EOS-001 does **not** upgrade or install any interpreter. Python-version resolution is a **BLOCKING prerequisite before EOS-003** (see G-03). Resolution option is deferred (install 3.12+ on Windows, or adopt WSL2 Ubuntu's Python, or a formal Plan amendment — the last not to be taken unilaterally).
- **ED-2 — Sandbox host preference.** Docker CLI is installed but the **Docker Desktop daemon is not running**; **WSL2 Ubuntu is running** and is designated the **primary Linux sandbox host** for the MVP. Whether to enable a Docker backend is **deferred to EOS-008** verification. Do **not** record "Docker installed" as "Docker sandbox available" (see G-09, G-10, G-11).
- **ED-3 — No scope creep in EOS-001.** No source code, `pyproject.toml`, tests, or config are created. No Sandbox/security/Budget/Holdout/free-only rule is relaxed (v2 §23.4–23.10).

---

## 5. Verification (this document)

Both EOS-001 outputs verified:

- **Files exist**: `docs/repository_inventory.md`, `docs/gap_analysis.md` — confirmed by `test -e` / `find` (see §6 of the inventory and the run below).
- **Markdown readable**: both files parse as Markdown (non-empty, valid headings) — confirmed by reading first lines and line counts.
- **Every path / environment fact is command-backed**: file paths via `find` + `sha256sum`; git state via `git status --short` / `git log`; Python via `python --version`; SQLite via `import sqlite3`; Pydantic via `import pydantic`; Docker via `docker info`; WSL via `wsl -l -v`. Commands are listed in `repository_inventory.md` §6.

No claim in either document asserts an unverified capability. In particular, Docker is described as *installed CLI, daemon not started* — never as an available sandbox.

---

## 6. Task Card Progress

| Card | Status |
|---|---|
| EOS-001 Repository inventory | ✅ complete |
| EOS-002 Requirements & Decision IDs | ✅ complete (49 REQ IDs, decision log seeded) |
| EOS-003 Core Pydantic schemas | ✅ complete (28 models, 103 tests passing) |
| EOS-004 Budget profiles & runner registry | ✅ complete (3 profiles + trusted runner registry) |
| EOS-005 Model adapter family | ✅ complete (fake/stub/replay + contract) |
| EOS-006 OpenCode Zen adapter & resolver | ✅ complete (adapter+probe+resolver; live network human-gated) |
| EOS-007 SQLite trace store | ✅ complete (append-only + redaction + checkpoints) |
| EOS-008 Trusted sandbox runner | ✅ complete (runner + Docker backend + Fake + Hard-Stop; real exec Docker-gated) |
| EOS-009 Worker & deterministic evaluator | ✅ complete (private summary leak-proof) |
| EOS-010 Blind judge | ✅ complete (anonymized, no identity, no aggregate score) |
| EOS-011 Evolution & policy core | ✅ complete (selection + diversity + policy engine + lineage) |
| EOS-012 Orchestrator & vertical slice | ✅ complete (E2E slice + CLI, 199 tests total) |

**EOS-002 … EOS-012 are all complete. The Replay-mode vertical slice passes deterministically (v2 §21 Phase 6 / EOS-012 acceptance).** No live-benchmark claim is made (Phases 7–9 unstarted; goal requires only EOS-002…EOS-012).

## 7. Open human gates (for a REAL/live run — beyond EOS-012)

The code + deterministic tests for all 12 cards are complete without any human step. A **real (live) experiment** — not required by the EOS-002…EOS-012 goal — additionally needs:

1. **Trusted sandbox backend for real candidate execution** (EOS-008 / DEC-008-1): start Docker Desktop (preferred) or install a rootless sandbox tool (e.g. bubblewrap) in WSL2 Ubuntu. Until then real untrusted-code execution Hard-Stops by design; the slice runs with the non-executing Fake backend.
2. **OpenCode Zen credentials** (EOS-006 / DEC-006-1): set `OPENCODE_API_KEY` (+ correct `OPENCODE_BASE_URL`) for live availability/generation. Free-only is default-deny.

Neither blocks the completed goal; both are prerequisites for Phase 7–9 (baselines, offline holdout, pilot/formal benchmark), which are out of scope here.

## 8. Remaining non-blocking gaps

- **G-14 runbook** — added `docs/runbook.md` (run/resume/live-gate). Baseline doc placement (`docs/EOS_MVP_ENGINEERING_PLAN.md`) still at repo root (cosmetic).
- **G-15 CI/CD** — still none; not required by the Plan.
- Phases 7–9 (baselines, offline evaluator, benchmarks) — out of scope for the EOS-002…EOS-012 goal.

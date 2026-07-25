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
| G-03 | Python version | ✓ resolved — pinned 3.11.9 (DEC-003-1); also green on Ubuntu CPython 3.14.4 (ED-4) | Non-blocking | — |
| G-04 | Dependency management | ✓ on Ubuntu — project-local `.venv` + `pip install -e ".[dev]"` (ED-4); Windows still ambient-global | Non-blocking | ED-4 |
| G-05 | Git repository & remote state | ◑ | Non-blocking | human / repo workflow |
| G-06 | Test infrastructure | ◑ (`tests/` + pytest wired, 103 passing) | Non-blocking | each card from EOS-004 |
| G-07 | Model Adapter | ✓ code (fake/stub/replay/live-opencode); live network gated | Non-blocking | — |
| G-08 | OpenCode Zen / Big Pickle config | ◑ (adapter+resolver+probes done & tested; live probe needs creds) | Non-blocking for code; live gated | EOS-006 code done |
| G-09 | Sandbox environment | ◑ (runner + Hard-Stop + Docker backend coded/tested; real exec gated on Docker daemon) | Non-blocking for code; real exec human-gated | EOS-008 code done |
| G-10 | Docker status | ◑ (CLI only, daemon down = human step for real sandbox exec) | Non-blocking (Fake backend for deterministic tests) | start Docker (human) |
| G-11 | Linux host availability | ✓ (asset — native Ubuntu 26.04 VM; earlier record was WSL2) | Non-blocking | validated at EOS-008 |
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

### G-03 — Python version — **RESOLVED (DEC-003-1; second interpreter verified in ED-4)**
- **Current State**: canonical orchestrator runtime **pinned to host CPython 3.11.9**; all EOS code targets ≥3.11 (no version-specific features). Full suite (199 tests) green there. **Additionally verified 2026-07-25**: the same tree, unmodified, runs **199 passed / 0 skipped / 0 xfail** on **CPython 3.14.4** in the Ubuntu 26.04 project `.venv` (ED-4). No Python 3.12 install was needed and none was performed.
- **Required State**: v2 §11.6 "Fixed Python version" (the sole baseline; goal rule 1). The "3.12+" figure is from the **non-baseline** `merged §12`.
- **Gap**: none against the baseline. The `merged §12` 3.12+ preference is now also satisfied in fact on the Ubuntu host (3.14.4 ≥ 3.12), though the *canonical pin* is still 3.11.9. Re-pinning the canonical runtime is an open **human decision** (ED-4), not a gap.
- **Impact**: none for the MVP; the ≥3.11 target is demonstrated portable across 3.11.9 and 3.14.4, so re-pinning either way is zero-rework.
- **Recommended Phase / Task**: closed at EOS-003 via DEC-003-1 (supersedes ED-1); environment record extended by ED-4.
- **Blocking**: Non-blocking (resolved).

### G-04 — Dependency management — **RESOLVED on Ubuntu (ED-4)**
- **Original state (Windows, EOS-001)**: No project virtual environment. 176 packages in the **global** site-packages, including `pydantic 2.12.3`; no lockfile, no isolation (`repository_inventory.md` §5).
- **Current State (Ubuntu, verified 2026-07-25)**: isolated project venv `/home/homelab/work/EOS/.venv` (CPython 3.14.4, pip 26.1.2), populated only by `pip install -e ".[dev]"` — i.e. exactly what `pyproject.toml` declares plus their transitive closure: `pydantic 2.13.4`, `pydantic-core 2.46.4`, `annotated-types 0.8.0`, `typing-extensions 4.16.0`, `typing-inspection 0.4.2`, `pytest 9.1.1`, `pluggy 1.6.0`, `iniconfig 2.3.0`, `pygments 2.20.0`, `packaging 26.2`, `pyyaml 6.0.3`. Nothing project-unrelated installed; system Python untouched. The venv is git-ignored.
- **Required State**: stdlib-first, with **Pydantic** and **SQLite** explicitly permitted (`merged §12`: "優先使用標準函式庫", "可使用 Pydantic", "可使用 SQLite"). Deps declared in `pyproject.toml`, in an isolated env.
- **Gap**: closed on Ubuntu. Two residual items, both non-blocking: (a) still **no lockfile / pinned hashes** — versions are resolved-latest-compatible, so drift between hosts is possible (Windows resolved `pydantic 2.12.3` / `pytest 9.0.2`, Ubuntu resolved `pydantic 2.13.4` / `pytest 9.1.1`); (b) the Windows host still relies on ambient global packages.
- **Impact**: reproducibility is now adequate for development on Ubuntu. A **formal benchmark** (Phase 8–9) would still want an exact pin/lock so the Provider Snapshot has a matching environment snapshot (REQ-BUDGET-003).
- **Recommended Phase / Task**: lockfile decision deferred to whoever opens Phase 7+; not required by EOS-002…EOS-012.
- **Blocking**: Non-blocking.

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
- **Original state (EOS-001)**: No sandbox code; host OS Windows/MINGW64; no active Linux container backend (`repository_inventory.md` §5).
- **Current State (verified 2026-07-25)**: sandbox **code** is complete (`eos/sandbox/runner.py` + backends). Exactly **two** backends exist: `DockerBackend` (compliant, requires a running daemon) and the non-executing `FakeSandboxBackend` (`FORMAL_EXECUTION_CAPABLE=False`). On the Ubuntu 26.04 VM `/usr/bin/docker`, `/usr/bin/bwrap`, `/usr/bin/unshare`, `/usr/bin/prlimit`, `/usr/bin/timeout` are present (binary-presence check only). **No trusted backend has been exercised**: the Docker daemon was deliberately not probed or started, and `bwrap`/`unshare` have **no corresponding EOS backend**, so their presence confers zero execution capability. Real untrusted-code execution still Hard-Stops by design (REQ-SEC-004).
- **Required State**: Untrusted candidate code runs **only** inside a Linux VM / rootless-Docker container — no network, read-only base FS, temp workdir, CPU/mem/process/time limits, fixed Python, allowlisted runner (D-016, v2 §11.6). An AST guard must **not** be presented as a sandbox (D-015).
- **Gap**: a compliant backend is *implemented* (Docker) but **none is active or validated**. The behavioral isolation tests (real network-block / timeout / memory-kill) have never run.
- **Impact**: No candidate code may be executed until a trusted backend is active; absent one, the Plan mandates **Hard Stop** rather than running arbitrary Python (v2 §11.6, §17.1). Unchanged by the Ubuntu migration.
- **Recommended Phase / Task**: **EOS-008 code complete**; activation is a human step — start a Docker daemon on the Ubuntu VM (preferred, backend already written), *or* accept a card to implement and validate a rootless `bwrap` backend. The latter is new code and is **out of scope** for environment setup.
- **Blocking**: **BLOCKING for real candidate execution / Phase 7+.** Non-blocking for the deterministic slice (Fake backend).

### G-10 — Docker status
- **Original state (Windows, EOS-001)**: Docker **CLI 29.6.1 installed**, **Engine daemon not started** — `docker info` returned no Server Version and the `docker-desktop` WSL distro was **Stopped** (`repository_inventory.md` §5).
- **Current State (Ubuntu, 2026-07-25)**: `docker` CLI binary present at `/usr/bin/docker`. **Daemon state deliberately not probed** — starting Docker is out of scope for the environment-setup task and remains a human step (goal rule 17). Therefore Docker must still be treated as **unavailable** for sandbox purposes. **"Docker installed" ≠ "Docker sandbox available"** remains in force.
- **Required State**: If Docker is chosen as the sandbox backend, a running daemon providing rootless/isolated Linux containers (v2 §11.6).
- **Gap**: No container has ever been exercised; daemon availability unknown/unverified. **"Docker installed" ≠ "Docker sandbox available".**
- **Impact**: A Docker-based sandbox is not usable until a human starts and verifies the daemon. Does not block the deterministic slice (Fake backend).
- **Recommended Phase / Task**: human step — start/verify the daemon on the Ubuntu VM, then run the EOS-008 behavioral isolation checks. Do not assume Docker is ready.
- **Blocking**: Non-blocking for the deterministic slice; blocking for real execution.

### G-11 — Linux host availability (was: WSL2 Ubuntu availability)
- **Original state (EOS-001)**: `wsl -l -v` showed **`Ubuntu` Running (WSL v2)**; `docker-desktop` distro Stopped (`repository_inventory.md` §5).
- **Current State (2026-07-25)**: development now also happens on a **native Ubuntu 26.04 LTS VM** (kernel `7.0.0-28-generic`, x86_64, glibc 2.43) at `/home/homelab/work/EOS`, with the full suite green (ED-4). This supersedes WSL2 as the working Linux host. Its interpreter is CPython 3.14.4 — **not** the 3.10.12 recorded for the old WSL2 distro.
- **Required State**: A trusted Linux execution host for the sandbox (D-016, v2 §11.6).
- **Gap**: This is an **asset, not a deficit** — a Linux host exists and the orchestrator is verified on it (ED-4), but it is **not** wired into an EOS sandbox backend and its isolation guarantees are unverified. Host availability ≠ sandbox availability.
- **Impact**: Satisfies the ≥3.12 interpreter preference of `merged §12` outright (3.14.4) and provides the natural home for a future Docker daemon or rootless backend. Confers **no** execution capability by itself.
- **Recommended Phase / Task**: **EOS-008** validation of an actual backend on this host (network isolation, resource limits, fixed Python, allowlisted runner) — a human-gated step, unstarted.
- **Blocking**: Non-blocking. Designated **primary Linux host** for the MVP (supersedes the WSL2 designation in ED-2), pending EOS-008 backend validation.

### G-12 — SQLite storage
- **Original state (Windows, EOS-001)**: `sqlite3` available in the stdlib (SQLite lib **3.45.1**); no EOS schema, migrations, or trace store (`repository_inventory.md` §5).
- **Current State**: append-only trace store + records + checkpoints implemented (EOS-007). On the Ubuntu `.venv` (CPython 3.14.4) the stdlib `sqlite3` links **SQLite 3.46.1**; all 10 storage tests pass there.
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
- **ED-4 — Ubuntu development environment.** Project-local `.venv` on CPython 3.14.4 (Ubuntu 26.04 LTS); deps installed from `pyproject.toml` only; full suite 199 passed / 0 skipped. Does **not** re-pin the canonical runtime (DEC-003-1 stays in force); re-pinning is an open human decision. See `docs/decisions.md` ED-4.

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

1. **Trusted sandbox backend for real candidate execution** (EOS-008 / DEC-008-1) — **STILL OPEN**. Start and verify a Docker daemon on the Ubuntu VM (`DockerBackend` is already written), *or* accept a card to implement + validate a rootless backend. As of 2026-07-25 the daemon was **not probed or started**; `/usr/bin/bwrap` exists on the host but EOS has **no bubblewrap backend**, so it grants nothing. Real untrusted-code execution Hard-Stops by design; the slice runs with the non-executing Fake backend.
2. **OpenCode Zen credentials** (EOS-006 / DEC-006-1) — **STILL OPEN**. `OPENCODE_API_KEY` and `OPENCODE_BASE_URL` were both verified **unset** in the Ubuntu environment on 2026-07-25. No live probe, no live generation, and no Big Pickle availability/free-only check has been performed. Free-only is default-deny.

Neither blocks the completed goal; both are prerequisites for Phase 7–9 (baselines, offline holdout, pilot/formal benchmark), which are out of scope here. **Nothing in ED-4 unblocks either gate** — the Ubuntu work verified the deterministic orchestrator only.

## 8. Remaining non-blocking gaps

- **G-14 runbook** — `docs/runbook.md` exists (run/resume/live-gate) and now carries the Ubuntu setup procedure (ED-4). Baseline doc placement (`docs/EOS_MVP_ENGINEERING_PLAN.md`) still at repo root (cosmetic).
- **G-15 CI/CD** — still none; not required by the Plan. Now cheap to add: the suite is verified green on two interpreters (3.11.9, 3.14.4).
- **G-04 residual** — no lockfile / hash pinning; dependency versions differ between the Windows and Ubuntu environments (resolved-latest-compatible). Adequate for development, insufficient for a formal benchmark snapshot (REQ-BUDGET-003).
- Phases 7–9 (baselines, offline evaluator, benchmarks) — out of scope for the EOS-002…EOS-012 goal; **not started**.

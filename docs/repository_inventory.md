# Repository Inventory

> **Task Card**: EOS-001 — Repository inventory and gap analysis
> **Baseline**: `EOS_MVP_Engineering_Plan_v2.md` (Implementation Baseline)
> **Generated**: 2026-07-24
> **Host**: LAPTOP-M7798RLD — Windows 11 Home 10.0.22621 (MINGW64_NT)
> **Purpose**: Record the *actual* repository state so no later phase plans on an unverified Greenfield assumption (Plan §21 Phase 0, EOS-001 acceptance criteria).

---

## 1. Summary

The repository is **conceptually planned but code-greenfield**:

- It contains **3 planning/specification Markdown documents** and nothing else.
- There is **zero source code, configuration, test, or package scaffolding**.
- Git is initialised with **no commits yet** on `main`; the three docs are **untracked**.
- A GitHub remote exists (`origin`) but nothing has been pushed.

This satisfies the EOS-001 requirement: subsequent phases must treat the code tree as empty *but* must honour the existing planning documents and git/remote reality (an already-named remote, an existing branch, a specific committer identity).

---

## 2. Git State

| Property | Value |
|---|---|
| Current branch | `main` |
| Commits | **none** (`No commits yet on main`) |
| Upstream | `origin/main` reported `[gone]` (never pushed) |
| Remote `origin` | `https://github.com/ChingFuHan/EOS.git` (fetch + push) |
| Committer identity | `Rickhan <rhan@risksoft.com>` |
| Stashes | none |
| `HEAD` | `ref: refs/heads/main` |
| `.gitignore` | **absent** |

`git status` (porcelain):

```
?? EOS_MVP_Engineering_Plan.md
?? EOS_MVP_Engineering_Plan_v2.md
?? eos_mvp_prompt_merged_big_pickle.md
```

---

## 3. File Inventory

Full recursive listing excluding `.git/`. These are the **only** paths present (verified — see §6).

| Path | Size | Type | Tracked | SHA-256 |
|---|---:|---|---|---|
| `EOS_MVP_Engineering_Plan_v2.md` | 37.6K (1716 lines) | Spec — **active baseline** | untracked | `5481651b929be6f0457662e3c2bdf114d85fb52bdfb035c9c24b9d3c9cffab4a` |
| `EOS_MVP_Engineering_Plan.md` | 54.8K (992 lines) | Spec — superseded v1 | untracked | `9b7db453f4846edb317e95cdee2f162dc52e52bb6da8c654098818775275ec1c` |
| `eos_mvp_prompt_merged_big_pickle.md` | 27.1K (1078 lines) | Prompt/context notes | untracked | `3ef89772f89d5890c65acc0c10a2ff331692114c10c800f1df8785c455c9592d` |

No directories exist besides `.git/`. No `docs/` existed prior to this task (created by EOS-001).

### Document roles

- **`EOS_MVP_Engineering_Plan_v2.md`** — the sole active Implementation Baseline. All work follows its Phases (§21) and Task Cards (§22).
- **`EOS_MVP_Engineering_Plan.md`** — earlier v1 of the plan. Retained for history; **not** authoritative. Larger byte size but fewer lines than v2; treat as superseded.
- **`eos_mvp_prompt_merged_big_pickle.md`** — merged prompt / research context for the Big Pickle model. Background material, not an implementation spec.

---

## 4. Code / Config / Test / Doc Presence

Checked against the Plan's target tree (§20):

| Category | Expected (Plan §20) | Present |
|---|---|---|
| Package root `eos/` | `core/`, `schemas/`, `providers/`, `agents/`, `evaluators/`, `sandbox/`, `evolution/`, `policies/`, `context/`, `storage/`, `reporting/`, `cli/` | **none** |
| `pyproject.toml` | required | **absent** |
| `README.md` | required | **absent** |
| `config/` | `experiment_draft.example.yaml`, `budget_profiles.yaml`, `runner_registry.yaml` | **absent** |
| `tests/` | unit/integration/e2e | **absent** |
| `benchmarks/` | `tasks/`, `public_tests/`, `private_tests/`, `sealed_holdout/`, `baselines/` | **absent** |
| `examples/` | sample tasks | **absent** |
| `docs/` | `EOS_MVP_ENGINEERING_PLAN.md`, `requirements.md`, `decisions.md`, `runbook.md` | **partial** — only the two EOS-001 outputs now exist |

No Python modules, no `__init__.py`, no dependency lockfiles, no CI config, no `.env`/secrets files.

---

## 5. Environment Snapshot

Recorded for later Phases (Plan §6.2 Resolve requires runtime-version and sandbox-backend detection; EOS-008 requires a trusted Linux/Docker sandbox).

| Tool | Result | Note |
|---|---|---|
| Python | **3.11.9** | Invoked as `python`; `python3` alias **not** present on this host. **Below the required Python 3.12+** — see `gap_analysis.md` §3 (Python version) |
| pip | 26.0.1 | bound to the Python 3.11 install |
| Global packages | 176 in the global site-packages; incl. `pydantic 2.12.3` | **No project venv** (`.venv`/`venv` absent) — no dependency isolation yet |
| `sqlite3` (stdlib) | present — SQLite lib 3.45.1 | via `python -c "import sqlite3"` |
| Docker CLI | 29.6.1 | **installed** (CLI only) |
| Docker daemon | **not started / unreachable** | `docker info` returned no Server Version; `docker-desktop` WSL distro is **Stopped** |
| WSL2 | `Ubuntu` — **Running** (v2); `docker-desktop` — Stopped (v2) | A live Linux environment is available |
| Git | 2.46.2.windows.1 | |
| OS | Windows 11 Home 10.0.22621 | Shell reports `MINGW64_NT-10.0-22621` |

**Sandbox implication** (detail in `gap_analysis.md` §3): the Plan mandates untrusted candidate code run only inside a Linux VM / container sandbox (D-016, §11.6). The host OS is Windows; a Linux path exists via **WSL2 Ubuntu (running)**, with a Docker backend as a possible alternative. No trusted sandbox backend is *active* yet.

> **Docker caveat**: "Docker CLI installed" must **not** be read as "Docker sandbox available". The Engine daemon is not started, and no container has been run; whether a Docker backend is usable is deferred to **EOS-008** verification. The MVP designates **WSL2 Ubuntu** as the primary Linux sandbox host.

> **Python-version caveat**: the required minimum is **Python 3.12+** (`eos_mvp_prompt_merged_big_pickle.md` §12; the v2 baseline states only "Fixed Python version", §11.6). The active interpreter is **3.11.9** — a real mismatch, tracked as a **blocking prerequisite before EOS-003** in `gap_analysis.md`. EOS-001 does **not** upgrade or install any interpreter.

---

## 6. Verification (EOS-001 `tests: verify listed paths exist`)

Every path listed in §3 was confirmed present via `find` / `ls`; no other files exist outside `.git/`. Reproduce with:

```bash
# 1. Confirm the only non-.git paths are the three planning docs + the new docs/
find . -not -path './.git/*' -not -name '.git' | sort

# 2. Confirm each inventoried file exists and matches its recorded hash
sha256sum EOS_MVP_Engineering_Plan_v2.md EOS_MVP_Engineering_Plan.md eos_mvp_prompt_merged_big_pickle.md

# 3. Confirm git has no commits and the docs are untracked
git status --short
git log --oneline   # -> "fatal: your current branch 'main' does not have any commits yet"

# 4. Environment facts (§5)
python --version
python -c "import sqlite3; print(sqlite3.sqlite_version)"
python -c "import pydantic; print(pydantic.VERSION)"   # global env only; no project venv
docker info        # no Server Version -> daemon not started
wsl -l -v          # Ubuntu = Running; docker-desktop = Stopped
```

Expected: listing shows only the three `.md` files plus `docs/repository_inventory.md` and `docs/gap_analysis.md`; hashes match §3; `git status --short` shows **four** untracked entries (the three planning docs plus `docs/`, which git collapses); `git log` reports no commits. Environment commands reproduce the §5 values.

---

## 7. Constraints Carried Forward

Per Plan §23 and the EOS-001 scope, later tasks must **not**:

- assume a Greenfield tree (this inventory is the reference);
- relax Sandbox, security, Budget, Holdout-isolation, or free-only rules;
- skip a Task Card or implement EOS-002+ before EOS-001 is accepted.

Next task card: **EOS-002 — Requirements and Decision IDs** (see `gap_analysis.md`, "Next Task Card"). EOS-002 is **not** started as part of EOS-001.

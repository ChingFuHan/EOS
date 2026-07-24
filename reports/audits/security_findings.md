# Security Findings — EOS MVP Independent Audit

> Every finding carries a file:line anchor. Severity: **CRITICAL / HIGH / MEDIUM / LOW / INFO**.
> **Headline: no CRITICAL or HIGH security finding.** No secrets, no shell injection, no `eval`/`exec`, no unsafe deserialization, no working-directory escape reachable from untrusted input, and no case of an agent being able to modify budget/sandbox/test-suite/holdout.

## 0. Static sweep results (all clean)

| Check | Command | Result |
|---|---|---|
| `shell=True` | `grep -rn "shell=True" eos/` | **none** |
| `eval`/`exec`/`compile` | `grep -rnE "\beval\(|\bexec\(|compile\("` | **none** (only `re.compile`) |
| `os.system`/`popen` | `grep -rnE "os\.system|os\.popen"` | **none** |
| `subprocess` | `grep -rn subprocess eos/` | only `eos/sandbox/backends/docker.py` (no `shell=True`, arg-vector form) |
| unsafe YAML | `grep -rn "yaml.load"` | **none**; only `yaml.safe_load` (registry.py:83,123) |
| hard-coded secrets | `grep -rniE "(api_key\|token\|secret\|password)\s*[=:]\s*['\"]…"` | only `api_key="demo-key"` placeholder (cli/demo.py:54) |
| `pickle`/`marshal` | grep | **none** |
| `TODO/FIXME/NotImplementedError` | grep | **none** (no stub/fake bodies; single bare `pass` is an empty exception subclass, state_machine.py:47) |

## 1. Positive controls verified (defensive posture)

These are the security-relevant invariants the Plan marks non-relaxable; each was confirmed by reading the code AND (where noted) by an independent runtime proof.

| Control | Anchor | Verification |
|---|---|---|
| No arbitrary shell test_command; fixed arg list, executable allowlist, per-arg token regex | `eos/sandbox/registry.py:24-65` | `test_registry.py` (shell args rejected) |
| Unknown runner_id rejected before execution | `eos/sandbox/registry.py:106-116`, `eos/sandbox/runner.py:76` | `test_runner.py::test_unknown_runner_rejected_before_execution` |
| No trusted sandbox => Hard-Stop, never in-process exec | `eos/sandbox/runner.py:78-81` | `test_runner.py::test_no_backend_hard_stops` |
| Fake backend never executes candidate code | `eos/sandbox/backends/fake.py:27-36` | `test_runner.py::test_fake_backend_does_not_execute_code` (poison code, `executed=False`) |
| AST used only for diversity features, never as a sandbox | `eos/evolution/diversity.py:27` | no exec anywhere; D-015 upheld |
| Policy Engine default-deny, sole mutation approver | `eos/policies/engine.py:19-51` | **runtime proof**: budget/sandbox/test_suite/max_total_tokens/genome_id/parent_genome_ids/safety_policy all denied |
| Protected genome identity not agent-mutable | `eos/schemas/strategy.py:41-52` (`AGENT_MUTABLE_FIELDS` excludes genome_id/parent_genome_ids) | `test_policy.py::test_protected_field_is_denied_default_deny` (bypasses schema via `model_construct`, engine still denies) |
| Worker marks candidate untrusted, never executes | `eos/agents/worker.py:76-82`, `eos/schemas/candidate.py:26` (`untrusted: Literal[True]`) | `test_worker.py` |
| Candidate NL has no control authority; policy parses only structured schema | `eos/policies/engine.py:25-46` | prompt-injection defense (REQ-SEC-008) |
| Judge output allowlist-filtered (drops smuggled `score`/keys) | `eos/evaluators/judge.py:89-95` | `test_judge.py::test_parse_drops_single_aggregate_score` |
| Free-only default-deny (undeterminable => Hard-Stop) | `eos/providers/probe.py:24-50`, `eos/core/resolver.py:73-77` | `test_resolver.py::test_undeterminable_pricing_hard_stops` |
| No silent model/provider swap | `eos/core/resolver.py:49-60` | `test_resolver.py::test_model_mismatch_hard_stops_no_silent_switch` |
| Trace append-only (DB triggers) + redaction on every write | `eos/storage/store.py:31-36,81,111,128` | `test_store.py::test_trace_is_append_only_no_update/no_delete` |
| Secret keys rejected in trace + values redacted | `eos/schemas/trace.py:19-22`, `eos/storage/redaction.py:13-45` | `test_store.py::test_trace_storage_redacts_secret_in_free_text` |
| API key never placed in trace/response | `eos/providers/opencode.py:91-92` (key only in request header, not stored) | header not persisted; `raw=body` is the response only |
| Live adapter forbids response cache | `eos/providers/base.py:82-86`, `eos/schemas/agent.py:45-49` | `test_adapters.py` |

## 2. Findings

### LOW

**L-1 — `free_only_verified` recorded True regardless of whether free-only was required.**
- **Anchor**: `eos/core/resolver.py:108`; schema constraint `eos/schemas/experiment.py:119-125`.
- **Detail**: `resolve_experiment` sets `free_only_verified=True` unconditionally; when `draft.free_only=False` the free-only check is skipped (probe.py:43 returns `True, "not required"`) yet the manifest still records verified=True. The manifest schema *also* requires it True to seal.
- **Risk**: Misleading provenance — a sealed manifest cannot express "free-only was not checked". Errs on the safe side (you cannot seal an *unverified-but-required* free-only run). No exploit.
- **Fix**: record `free_only_required` separately, or set `free_only_verified = (verified if draft.free_only else None/false)` and relax the schema accordingly.

**L-2 — DockerBackend does not enforce CPU-seconds or file-size limits.**
- **Anchor**: `eos/sandbox/backends/docker.py:40-52`; unused fields `eos/sandbox/runner.py:27,31`.
- **Detail**: Args set `--memory`, `--memory-swap`, `--pids-limit`, `--network none`, `--read-only`, tmpfs `/work` size, and a hard-coded `--cpus 1.0`. `SandboxLimits.cpu_seconds` and `file_size_bytes` are never mapped (no `ulimit`/`--ulimit`). Wall-clock is enforced via the subprocess `timeout`.
- **Risk**: A candidate could consume unbounded CPU-seconds within the wall-clock window, or write a large file up to the tmpfs size. Bounded by wall-clock + tmpfs size, so limited. **Untested** (daemon down) — part of RB-1.
- **Fix**: add `--ulimit cpu=<cpu_seconds>` and `--ulimit fsize=<file_size_bytes>` (or enforce in-container) when the live backend is enabled.

**L-3 — Unguarded relative-path join when staging files into the sandbox tempdir (defense-in-depth).**
- **Anchor**: `eos/sandbox/backends/docker.py:56-59` (`Path(src_dir) / name` for each key in `files`).
- **Detail**: Filenames come from `files` dict **keys**. Today those keys are trusted (`"candidate.py"` + suite filenames from the registry/task). A key like `"../../x"` would write outside `src_dir` on the host *before* the read-only mount. Not attacker-reachable in the current wiring (the untrusted candidate is a *value*, not a key), so this is hardening, not a live vulnerability.
- **Fix**: validate each `name` is a safe relative path (reject `..`, absolute paths) before writing; this is untested code (daemon down), so add the guard alongside RB-1 work.

**L-4 — Budget field coverage / wall-clock charging gaps (informational, non-security).**
- **Anchors**: `eos/schemas/trace.py:49-56` (no `peak_context_tokens`/`rate_limit_events`); `eos/core/orchestrator.py:64-67` (wall-clock not charged).
- **Detail**: See REQ-BUDGET-001/005 in the traceability report. No security impact; affects fairness accounting fidelity.

### INFO

**I-1 — Coarse failure classification via substring match on pytest stdout.**
- **Anchor**: `eos/evaluators/deterministic.py:30-41` (`"TypeError" in stdout`, `"Error" in stdout`).
- **Detail**: Failure categories are derived by scanning the full pytest stdout. This could misclassify categories, but the raw stdout is **never** placed in the returned `PrivateTestResult` (which has no field for it), so there is **no leak** of test source/assertions/hidden IO. Leak-proofness is structural (candidate.py:63-73). Informational only.

**I-2 — `demo-key` placeholder present in demo code.**
- **Anchor**: `eos/cli/demo.py:54` (`OpenCodeAdapter(api_key="demo-key", …)`).
- **Detail**: A non-secret literal used only with the in-memory fake transport (`_resolver_transport`); no network call is made and no real credential is embedded. Acceptable for a deterministic demo. Not a secret.

## 3. Repository-integrity / secret-hygiene

- **`.gitignore`** covers `__pycache__/`, `*.py[cod]`, `.venv/`/`venv/`/`env/`, `.pytest_cache/`, `*.sqlite`/`*.sqlite3`/`*.db`, `.env`, `*.secret`. `git check-ignore` confirmed `__pycache__`, `.env`, `*.pyc`, `reports/x.db` are all ignored.
- **No committed artifacts**: repo has **zero commits**; on disk there are only source `.pyc`/`__pycache__` (git-ignored), no `.db`/`.sqlite`/`.log`/`.env`, and no files >200 KB.
- **TraceStore default** is `:memory:` (store.py:61); on-disk stores would land as `*.db`/`*.sqlite` which are git-ignored.

## 4. Security verdict

**PASS_WITH_LIMITATIONS (deterministic).** The security-critical, non-relaxable controls are implemented and — for the deterministic core — verified, several by adversarial/runtime proof. The only true security-relevant gaps (L-2, L-3) live in the **untested, human-gated Docker backend** and are not reachable from untrusted input in the current wiring; they must be closed as part of enabling the live sandbox (RB-1). No relaxation of sandbox, budget, holdout, mutation-allowlist, or free-only rules was found.

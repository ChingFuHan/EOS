# EOS MVP — Independent Release Audit

> **Role**: Independent Release Auditor (adversarial; the prior agent's completion claim is *not* trusted).
> **Baseline**: `EOS_MVP_Engineering_Plan_v2.md` (sole authoritative spec).
> **Scope of the audited claim**: prior agent claims EOS-001 … EOS-012 complete (Plan **Phases 0–6**), with `199 passed / exit 0`.
> **Audit date**: 2026-07-25
> **Method**: 100% of `eos/` source read first-hand; full test suite re-run independently; targeted behavior tests re-run by node id; runtime proofs executed; static/security greps; repository-integrity checks. No reliance on Task Reports for status.
> **Auditor changes to code**: **none** (the artifact was left intact to preserve audit independence; all findings are documented, not patched).

---

## audit_result

```yaml
audit_result:
  deterministic_core: PASS
  sandbox_live: NOT_VERIFIED
  big_pickle_live: NOT_VERIFIED
  benchmark_ready: NOT_VERIFIED
overall_status: PASS_WITH_LIMITATIONS

release_blockers:
  # Blockers for a REAL / LIVE run only. NOT blockers for the deterministic
  # EOS-001..012 goal, which is met. All are documented human gates, not silent relaxations.
  - id: RB-1
    title: Sandbox Live not verified — Docker daemon down; behavioral isolation never executed
    detail: >
      DockerBackend.available() returns False in this environment (docker info has no
      ServerVersion). SandboxRunner.run_candidate Hard-Stops correctly (eos/sandbox/runner.py:78),
      but the isolation guarantees required by REQ-SEC-003 (no-network, read-only rootfs,
      memory/pid/time limits) have NEVER been exercised against a live backend. The suite proves
      only the ARGUMENT VECTOR (test_docker_run_args_are_compliant) and the Hard-Stop path.
    gate: start Docker Desktop (or install a rootless sandbox e.g. bubblewrap in WSL2 Ubuntu).
  - id: RB-2
    title: Big Pickle Live not verified — no OpenCode Zen credentials; no live probe/generation ever run
    detail: >
      OpenCodeAdapter is code-complete and the only FORMAL_BENCHMARK_CAPABLE adapter, but with no
      OPENCODE_API_KEY it reports unavailable by construction. Availability probe, capability probe,
      and the free-only policy check have never executed against the real endpoint. The Replay E2E
      slice does NOT substitute for a live verification (D-018 / REQ-DATA-009).
    gate: set OPENCODE_API_KEY (+ correct OPENCODE_BASE_URL) and run a live resolve.

high_findings: []   # No security holes, no fake/shell-stub implementations, no coverage lies were found.

medium_findings:
  - id: M-1
    req: REQ-EVO-007 / v2 §17.2
    title: Two-round no-improvement early stop is NOT implemented in the orchestrator.
    evidence: >
      selection.py implements the all-failed fallback (keep fewest-failures, children_needed=2)
      at eos/evolution/selection.py:83-96, but the orchestrator loop (eos/core/orchestrator.py:142-168)
      only early-stops when all candidates pass (line 155) or the next population is empty. There is
      no counter for "two consecutive rounds without improvement", so that stop condition is absent.
    impact: A degenerate run could burn the full max_rounds budget instead of stopping early. Bounded
      by the (working) budget hard-stop, so not a safety issue — a fidelity gap vs the fixed algorithm.
  - id: M-2
    req: REQ-DATA-003 / v2 §6.2
    title: Resolver accepts runtime-version, sandbox-backend, and task-set as INPUTS rather than probing them.
    evidence: >
      resolve_experiment (eos/core/resolver.py:33-43) performs availability probe, model/provider
      no-swap check, capability probe, and free-only check, but runtime_hash, sandbox_backend, and
      task_set_hash are passed-in parameters — runtime-version detection, sandbox-backend detection,
      and task-set validation are not actually performed by the resolver.
    impact: The sealed manifest can record a sandbox_backend / runtime that was never probed. For the
      deterministic slice this is benign; for a live run it weakens the "Resolve" guarantee.
  - id: M-3
    req: EOS-010 integration / v2 §16
    title: Blind Judge is implemented + unit-tested but NOT wired into the vertical slice.
    evidence: >
      The state machine defines a BLIND_JUDGE state (eos/core/state_machine.py:18,35) but the
      orchestrator transitions DETERMINISTIC_EVALUATE -> SELECT and never invokes BlindJudge
      (eos/core/orchestrator.py:149). Documented as intentional in DEC-012-1 (deterministic evidence
      is primary, D-008). Flagged as a coverage note, not a defect: EOS-010 is verified in isolation
      (tests/evaluators/test_judge.py) but has zero integration coverage.

low_findings:
  - id: L-1
    title: free_only_verified is hard-coded True even when the draft did not require free-only.
    evidence: eos/core/resolver.py:108 (free_only_verified=True unconditionally); the manifest
      schema then also requires it True (eos/schemas/experiment.py:119-125). A free_only=False draft
      would still seal with verified=True. Errs safe but mislabels metadata.
  - id: L-2
    title: DockerBackend does not enforce cpu_seconds or file_size_bytes limits.
    evidence: eos/sandbox/backends/docker.py:40-52 sets --memory/--pids-limit/--network/--read-only
      and a hard-coded --cpus 1.0, but SandboxLimits.cpu_seconds and file_size_bytes
      (eos/sandbox/runner.py:27,31) are never mapped to docker args. Nominal, and untested (daemon down).
  - id: L-3
    title: Budget accounting omits peak_context_tokens and rate_limit_events (REQ-BUDGET-001).
    evidence: TraceEvent (eos/schemas/trace.py) and BudgetGuard.snapshot (eos/core/budget_guard.py:56)
      capture tokens/requests/retries/rounds/wall_clock/monetary_cost/quota_metadata, but not
      peak_context_tokens or rate_limit_events named in v2 §7.
  - id: L-4
    title: Wall-clock is never charged to the budget guard in the slice.
    evidence: Orchestrator.charge(...) (eos/core/orchestrator.py:64-67) omits wall_clock_seconds;
      fake latency is 0.0. The wall-clock hard-limit is coded (budget_guard.py:51) but unexercised.
  - id: L-5
    title: Docker file-staging joins caller-provided filenames without a relative-path guard (defense-in-depth).
    evidence: eos/sandbox/backends/docker.py:56-59 writes Path(src_dir)/name for each key in `files`.
      Keys are currently trusted (candidate.py + registry/task suite names), so not attacker-reachable,
      but an unguarded join would traverse if a future caller passed an untrusted "../" filename.
  - id: L-6
    title: Task._no_holdout_in_task is a no-op validator; Pydantic model_fields-on-instance deprecation in a test.
    evidence: eos/schemas/task.py:84-87 returns self with no check (Task structurally has no holdout
      field, so harmless). tests/e2e/test_vertical_slice.py:137 triggers a PydanticDeprecatedSince211
      warning (the suite's single warning).

verified_claims:
  - "199 tests collected & passed; 0 failed, 0 skipped, 0 xfailed, exit 0 — reproduced independently (3.82s)."
  - "Suite is order-independent: every test directory passes in isolation; passes from a fresh rootdir."
  - "Deterministic core faithfully implements Plan Phases 0–6; not a shell/stub/fake facade."
  - "Three-layer test isolation is STRUCTURAL: sealed_holdout_suite_ref is rejected in runtime context (task.py:65); sealed manifest, FinalResult, AnonymizedCandidate, PrivateTestResult have no holdout field; Orchestrator.run has no holdout parameter (proven by test_no_holdout_anywhere inspecting __code__.co_varnames)."
  - "Sandbox Hard-Stops when no trusted backend (runner.py:78); FakeSandboxBackend never executes candidate code (proven with poison code, executed=False)."
  - "Policy Engine is default-deny and the sole mutation approver; runtime proof: mutations targeting budget/sandbox/test_suite/max_total_tokens/genome_id/parent_genome_ids/safety_policy are all denied (child=None); only allowlisted genome fields approve."
  - "Free-only policy is default-deny: undeterminable pricing => not verified => resolver Hard-Stop (probe.py:41-50, resolver.py:74-77)."
  - "Adapter family Fake/Stub/Replay/Live separated; Live forbids response cache (base.py:82-86); only OpenCodeAdapter is FORMAL_BENCHMARK_CAPABLE; ReplayAdapter refuses to be benchmark-capable and never falls back to live."
  - "SQLite trace is append-only (DB triggers RAISE ABORT) and every write passes redact() (store.py); TraceEvent rejects secret-bearing metadata keys."
  - "No secrets, no shell=True, no eval/exec/compile, no unsafe yaml (yaml.safe_load only). .gitignore covers .env/pyc/__pycache__/*.db/*.sqlite/venv (git check-ignore confirmed)."

unverified_claims:
  - "Sandbox behavioral isolation (network block, timeout kill, memory kill, fs isolation) — coded, NEVER executed against a live backend (Docker daemon down)."
  - "Big Pickle live availability/capability/free-only — NEVER executed against the real OpenCode Zen endpoint (no credentials)."
  - "Full three-layer holdout FLOW — only the schema + isolation exist; there is NO Offline Evaluator implementation (eos/evaluators/offline.py is absent). Holdout is never actually run by anything."
  - "'199 tests' as a completeness signal — TRUE count, but 82/199 (test_serialization.py=57, test_immutability.py=25) are parameterized schema round-trip/immutability cases across ~28 models; distinct behavior-level tests number ~117. Not a defect — noted for transparency against over-counting."

recommended_next_actions:
  - "1. (Human gate B) Start Docker Desktop or install a rootless sandbox in WSL2, then run real isolation tests (no-network / timeout / memory-kill / fs) to verify Sandbox Live."
  - "2. (Human gate C) Set OPENCODE_API_KEY (+ OPENCODE_BASE_URL) and run a live resolve to verify availability/capability/free-only against Big Pickle."
  - "3. Implement the two-round no-improvement early stop in the orchestrator (M-1, REQ-EVO-007)."
  - "4. Either wire the Blind Judge into the slice or mark BLIND_JUDGE as an explicitly-skipped state (M-3)."
  - "5. Make the resolver actively detect runtime-version / sandbox-backend / task-set rather than accept them as inputs (M-2, REQ-DATA-003)."
  - "6. Capture peak_context_tokens and rate_limit_events; charge wall-clock in the loop (L-3, L-4)."
  - "7. Correct free_only_verified labeling for non-free drafts (L-1)."
  - "8. Proceed to Phase 7 (baselines, Offline Evaluator impl, Budget Parity Validator) — out of scope for EOS-001..012; required before ANY benchmark claim (Plan rule 13)."
  - "9. RECOMMENDED: perform the first human-approved commit of the EOS-001..012 deterministic core (see commit message below). The tree is clean; .gitignore is correct; no artifact would leak into git."
```

---

## 1. What was audited, and how

The repository has **no git commits yet** (`main`, zero commits; everything untracked). The audited claim is that a prior coding agent completed the first 12 Task Cards (`EOS-001`…`EOS-012`) — i.e. Plan **Phases 0–6** — with a green suite.

Evidence gathered independently:

| Activity | Result |
|---|---|
| Full suite re-run (`python -m pytest tests -rA`) | **199 passed, 1 warning, exit 0, 3.82s** |
| Collection count | **199** (sum of per-file counts; matches the claim) |
| Per-directory isolation runs (10 dirs) | each dir passes alone → no cross-dir order coupling |
| Fresh-rootdir run (`--rootdir=<tmp>`) | exit 0, zero failed/error → no cwd/rootdir coupling |
| 15 targeted behavior tests re-run by node id | **15 passed** |
| Runtime proof: policy default-deny on protected fields | all 7 protected/foreign fields **denied**, legal field **approved** |
| Source coverage | **100%** of `eos/` (~5,164 LOC across ~40 modules) read first-hand |
| Static/security greps | no `shell=True`, no `eval/exec/compile`, no unsafe YAML, no secrets |
| Repository integrity | `.gitignore` complete; no DB/log/env/large artifacts; pyc present but git-ignored |

**Bottom line:** the prior agent's `199/exit 0` claim is **true and reproducible**, and — unusually — the implementation behind it is **genuine and faithful**, not a stub facade. The limitations are the two live gates (sandbox, Big Pickle) that the prior agent itself documented as human steps, plus a small set of fidelity gaps (M-1, M-2, M-3) and low-severity items.

## 2. Scope calibration (critical to reading this audit)

The audit prompt lists checks that belong to Plan **Phases 7–9** (baselines, Offline Evaluator running the holdout, Budget Parity Validator comparing *actual* usage, pilot benchmark). **None of those are part of EOS-001…EOS-012.** They are therefore graded **NOT_VERIFIED / deferred-by-design**, not FAIL — grading them FAIL would punish the tree for not having built out-of-scope phases. Where a Phase 7–9 capability is *claimed* complete, that would be a finding; **no such over-claim was found** — the Task Reports and `gap_analysis.md` explicitly scope out Phases 7–9 and make no benchmark/hypothesis claim (Plan rules 12–13 honored).

## 3. Readiness grades (A/B/C/D — independently judged)

- **A. Deterministic Core — PASS.** 199 green, faithful implementation, structural isolation, reproducible, order- and rootdir-independent. Runtime proofs confirm the hard security invariants.
- **B. Sandbox Live — NOT_VERIFIED.** Docker daemon down; only the arg vector and Hard-Stop path are tested; real isolation never ran. **Release blocker for any real candidate execution.**
- **C. Big Pickle Live — NOT_VERIFIED.** No credentials; live availability/capability/free-only never ran. Replay ≠ Live. **Release blocker for any real benchmark.**
- **D. Benchmark Ready — NOT_VERIFIED.** Phases 7–9 unstarted by design: no baselines, no Offline Evaluator implementation, no Budget Parity Validator, no reporting/pilot. Cannot enter Pilot yet.

`overall_status: PASS_WITH_LIMITATIONS` — the **EOS-001…EOS-012 deterministic goal is met**; live and benchmark readiness are explicitly *not* claimed and are correctly gated.

## 4. Recommendation on the first commit

**Recommended: yes — do a first human-approved commit of the deterministic core**, scoped to Phases 0–6, explicitly not claiming live/benchmark readiness. The working tree is clean and `.gitignore` correctly excludes caches/DBs/secrets, so nothing unwanted would enter history. The auditor did **not** commit (per the audit's own constraint).

Suggested commit message:

```text
feat: EOS MVP deterministic core (EOS-001..012, Plan Phases 0-6)

Schemas, adapters (fake/stub/replay/live-opencode), resolver, sandbox
runner (Docker backend + Hard-Stop), append-only SQLite trace + redaction,
worker + deterministic evaluator, blind judge, fixed selection + diversity,
policy-gated mutation, multi-round orchestrator + checkpoint/resume, and a
deterministic Replay/Fake vertical slice. 199 tests pass (exit 0).

NOT included / NOT claimed: live sandbox verification (Docker daemon down),
live Big Pickle verification (no credentials), and Phases 7-9 (baselines,
offline holdout evaluator, budget parity validator, pilot benchmark).
No EOS-hypothesis or benchmark claim is made (Plan rules 12-13).
```

## 5. Companion reports
- `reports/audits/requirements_traceability.md` — all 49 Requirement IDs mapped to code + tests + status.
- `reports/audits/security_findings.md` — every security finding with file:line.
- `reports/audits/test_evidence.md` — exact commands, environment, and full test statistics.

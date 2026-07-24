# Requirement Traceability Matrix — EOS MVP

> **Baseline**: `docs/requirements.md` (49 stable IDs) against `EOS_MVP_Engineering_Plan_v2.md`.
> **Rule**: status derived from **actual code + tests**, never from Task Reports.
> **Status vocabulary**: `implemented_and_verified` · `implemented_not_verified` · `partially_implemented` · `missing` · `deferred_by_design`.

## Summary counts (49 total)

| Status | Count | IDs |
|---|---:|---|
| implemented_and_verified | 34 | EVO-001,004,005,006,008,009,010; EVAL-001,003,004,005,007,008,009,010; SEC-001,002,004,005,006,007,008,009,010,011; BUDGET-002,004,007; DATA-001,002,004,005,006,007,008,010 |
| implemented_not_verified | 2 | SEC-003 (sandbox live), DATA-009 (live-benchmark guard) |
| partially_implemented | 6 | EVO-007, EVAL-002, BUDGET-001, BUDGET-005, DATA-003, EVO-002/003(hist) |
| deferred_by_design (Phase 7–9) | 7 | EVAL-006, EVAL-011, BUDGET-003, BUDGET-006, EVO-003, + offline flow of EVAL-005/010 |
| missing | 0 | — |

> Note: a few IDs (EVAL-005, EVAL-010, EVO-002) are *verified at the runtime/isolation level* but have an offline/Phase-7 portion that is deferred; they are listed under their strongest applicable status with the deferral noted.

---

## REQ-EVO — Evolution

```yaml
REQ-EVO-001:
  implementation_files: [eos/schemas/strategy.py:62 (ExecutionStrategy), :22 (StrategyGenome)]
  verification_tests: [tests/schemas/test_serialization.py, tests/schemas/test_validation.py]
  status: implemented_and_verified
  evidence: The evolution individual is ExecutionStrategy carrying a StrategyGenome; candidate text is a separate Candidate schema. Selection operates on genomes, not answer text.
  notes: D-005 honored.

REQ-EVO-002:
  implementation_files: [eos/core/orchestrator.py (single-task loop)]
  verification_tests: [tests/e2e/test_vertical_slice.py]
  status: implemented_and_verified
  evidence: Orchestrator runs a single Task's rounds; no cross-task/meta-evolution code path exists.
  notes: Task-level only (D-006). Verified by absence of any meta loop.

REQ-EVO-003:
  implementation_files: []
  verification_tests: []
  status: deferred_by_design
  evidence: No cross-task history store or auto-modification path exists; nothing feeds a prior run into the next.
  notes: Offline-history analysis is Phase 13+/Phase 7 territory (D-007). Compliant by non-existence.

REQ-EVO-004:
  implementation_files: [eos/schemas/strategy.py:29-38]
  verification_tests: [tests/schemas/test_serialization.py, tests/schemas/test_validation.py]
  status: implemented_and_verified
  evidence: Genome carries genome_id, parent_genome_ids, role_set, prompt_versions, context_policy, task_decomposition, workflow_steps, revision_policy, generation_parameters, model_assignments.

REQ-EVO-005:
  implementation_files: [eos/schemas/common.py:128-131 (constants), eos/evolution/selection.py:47, eos/core/orchestrator.py:102-113]
  verification_tests: [tests/evolution/test_selection.py::test_next_population_is_always_three_all_failed]
  status: implemented_and_verified
  evidence: Population fixed at 3 (elite 1 / diversity survivor 1 / mutation child 1); _next_population caps to 3.

REQ-EVO-006 (HARD):
  implementation_files: [eos/evolution/selection.py:47-96]
  verification_tests: [tests/evolution/test_selection.py]
  status: implemented_and_verified
  evidence: The exact 7-step algorithm (eliminate violators -> eliminate hard-fails -> rank by private pass -> Elite -> Diversity Survivor -> 1 mutation child -> size 3). No invented rules.

REQ-EVO-007:
  implementation_files: [eos/evolution/selection.py:83-96 (all-failed fallback), eos/core/orchestrator.py:155 (early stop)]
  verification_tests: [tests/evolution/test_selection.py::test_all_failed_fallback_keeps_fewest_failures_and_two_children]
  status: partially_implemented
  evidence: All-failed fallback (keep fewest-failures, generate 2 distinct children) is implemented & tested. The "early-stop after 2 consecutive no-improvement rounds" is NOT implemented — orchestrator only early-stops on all-pass or empty next population.
  notes: FINDING M-1. Bounded by the working budget hard-stop, so not a safety issue.

REQ-EVO-008:
  implementation_files: [eos/evolution/diversity.py, eos/evolution/selection.py:62-72]
  verification_tests: [tests/evolution/test_diversity.py]
  status: implemented_and_verified
  evidence: Diversity v1 uses ast_node_histogram, algorithmic_pattern_tags, code_length_bucket, control_flow_shape, failure_category_vector; used ONLY for survivor tie-break, never overriding correctness (elite chosen purely by pass count first).

REQ-EVO-009 (HARD):
  implementation_files: [eos/schemas/strategy.py:41-52 (AGENT_MUTABLE_FIELDS), eos/schemas/common.py:115-125 (MUTATION_FIELD_MAP, 9 ops), eos/evolution/mutation.py:19-39, eos/policies/engine.py:29-46]
  verification_tests: [tests/policies/test_policy.py, "runtime proof (this audit)"]
  status: implemented_and_verified
  evidence: 9-op allowlist; forbidden targets (core code/budget/safety/sandbox/test suite/trace/holdout/paid-model) are not genome fields and are additionally denied by the engine. Runtime proof denied budget/sandbox/test_suite/max_total_tokens/genome_id/parent_genome_ids/safety_policy.

REQ-EVO-010 (HARD):
  implementation_files: [eos/policies/engine.py (sole approver), eos/evolution/mutation.py (apply only via engine)]
  verification_tests: [tests/policies/test_policy.py::test_protected_field_is_denied_default_deny]
  status: implemented_and_verified
  evidence: Mutations are proposed (LLM in live; synthesized in the slice) but approved only by the deterministic PolicyEngine, which is the only caller of apply_mutation.
  notes: In the deterministic slice proposals are generated by _propose(), not by an LLM; the approval gate is fully deterministic per D-011.
```

## REQ-EVAL — Evaluation & Test Isolation

```yaml
REQ-EVAL-001 (HARD):
  implementation_files: [eos/schemas/task.py:43-70 (TestSuiteSpec: public/private/holdout refs + context)]
  verification_tests: [tests/schemas/test_validation.py::test_runtime_suite_forbids_holdout_ref]
  status: implemented_and_verified
  evidence: Three layers modeled; runtime vs offline context distinguished.

REQ-EVAL-002:
  implementation_files: [eos/agents/worker.py:27-38 (public visible), eos/evolution/selection.py (deterministic basis)]
  verification_tests: [tests/agents/test_worker.py]
  status: partially_implemented
  evidence: Public tests are worker-visible and are NOT the final selection basis (private/deterministic is). The "must not overlap the holdout" constraint is not enforced by code — there are no concrete suites yet and no offline evaluator to compare against.
  notes: Overlap enforcement deferred to Phase 7 (needs real suites).

REQ-EVAL-003 (HARD):
  implementation_files: [eos/evaluators/deterministic.py:68-82, eos/schemas/candidate.py:63-73 (PrivateTestResult)]
  verification_tests: [tests/evaluators/test_deterministic.py]
  status: implemented_and_verified
  evidence: Private evaluation returns only passed/failed counts + coarse failure_categories + resource_violations; the private suite source is never referenced in the returned object.

REQ-EVAL-004 (HARD):
  implementation_files: [eos/schemas/candidate.py:63-73]
  verification_tests: [tests/evaluators/test_deterministic.py, tests/schemas/test_serialization.py]
  status: implemented_and_verified
  evidence: PrivateTestResult has NO field capable of holding test source, full assertions, hidden IO, or holdout — leak-proof by construction (extra='forbid').

REQ-EVAL-005 (HARD):
  implementation_files: [eos/schemas/task.py:64-70, eos/schemas/experiment.py:94-98, eos/orchestration/synthesizer.py, eos/core/orchestrator.py:7]
  verification_tests: [tests/e2e/test_vertical_slice.py::test_no_holdout_anywhere]
  status: implemented_and_verified
  evidence: sealed_holdout_suite_ref forbidden in runtime context; sealed manifest/FinalResult/Orchestrator.run carry no holdout field/param. The run cannot obtain the holdout path.
  notes: Offline execution of the holdout is deferred (no offline evaluator impl); the ISOLATION guarantee is fully verified.

REQ-EVAL-006 (HARD):
  implementation_files: [eos/schemas/result.py:38-64 (OfflineEvaluationResult only)]
  verification_tests: []
  status: deferred_by_design
  evidence: Schema documents a separate process/permission boundary; NO offline evaluator implementation exists to run in a different process.
  notes: Phase 7. Isolation (no back-flow) holds structurally because nothing runs the holdout.

REQ-EVAL-007 (HARD):
  implementation_files: [eos/schemas/task.py:64-70, eos/schemas/experiment.py:94-98]
  verification_tests: [tests/schemas/test_validation.py::test_runtime_suite_forbids_holdout_ref]
  status: implemented_and_verified
  evidence: sealed_holdout_suite_ref exists only where context=offline; runtime manifest has no such field.

REQ-EVAL-008:
  implementation_files: [eos/evolution/selection.py:56-81 (rank by private pass), eos/core/orchestrator.py]
  verification_tests: [tests/evolution/test_selection.py]
  status: implemented_and_verified
  evidence: Deterministic evidence (private pass count) is the primary selection basis; judge is supplementary/omitted (D-008).

REQ-EVAL-009 (HARD):
  implementation_files: [eos/evaluators/judge.py, eos/schemas/candidate.py:83-91 (JudgeResult, no score)]
  verification_tests: [tests/evaluators/test_judge.py::test_order_randomization_is_seeded_and_varies, ::test_judge_result_has_no_score_field, ::test_anonymize_strips_identity_fields]
  status: implemented_and_verified
  evidence: Judge sees AnonymizedCandidate (label+code+counts, no identity), seeded-shuffled order, no provider/role; parse drops any 'score'; JudgeResult has no aggregate field.

REQ-EVAL-010 (HARD):
  implementation_files: [eos/evaluators/judge.py:7 (no holdout), eos/schemas/result.py]
  verification_tests: [tests/evaluators/test_judge.py]
  status: implemented_and_verified
  evidence: In-loop judge reads no holdout; the offline evaluator is a separate schema/boundary.
  notes: Offline evaluator impl deferred (Phase 7); in-loop side fully isolated.

REQ-EVAL-011:
  implementation_files: [eos/schemas/result.py:38-64]
  verification_tests: []
  status: deferred_by_design
  evidence: Only the OfflineEvaluationResult schema exists; no evaluator produces it and no separate manifest/permission runner is implemented.
  notes: Phase 7.
```

## REQ-SEC — Security & Authority

```yaml
REQ-SEC-001 (HARD):
  implementation_files: [eos/sandbox/registry.py:24-65 (_SAFE_ARG, _ALLOWED_EXECUTABLES), eos/schemas/task.py:18-27,30-41 (TestRunnerSpec)]
  verification_tests: [tests/sandbox/test_registry.py, tests/schemas/test_validation.py::test_runner_id_rejects_shell]
  status: implemented_and_verified
  evidence: No arbitrary shell test_command; runner command is a fixed validated arg list, executable allowlisted, every arg a plain token.

REQ-SEC-002 (HARD):
  implementation_files: [eos/sandbox/registry.py:106-116, eos/sandbox/runner.py:76]
  verification_tests: [tests/sandbox/test_registry.py::test_unknown_runner_is_rejected, tests/sandbox/test_runner.py::test_unknown_runner_rejected_before_execution]
  status: implemented_and_verified
  evidence: Unknown runner_id raises UnknownRunnerError before any execution.

REQ-SEC-003 (HARD):
  implementation_files: [eos/sandbox/backends/docker.py:40-52 (compliant arg profile)]
  verification_tests: [tests/sandbox/test_runner.py::test_docker_run_args_are_compliant (args only)]
  status: implemented_not_verified
  evidence: Docker args set --network none, --read-only, --memory/--memory-swap, --pids-limit, tmpfs workdir, fixed image python:3.11-slim, wall-clock timeout. BUT no live daemon => isolation (network/timeout/memory/fs) never actually exercised. cpu_seconds & file_size_bytes limits are not mapped to args (L-2).
  notes: RELEASE BLOCKER RB-1 for live. AST guard is never presented as a sandbox (REQ-SEC-005 upheld).

REQ-SEC-004 (HARD):
  implementation_files: [eos/sandbox/runner.py:69-85 (SandboxUnavailableError on no backend)]
  verification_tests: [tests/sandbox/test_runner.py::test_no_backend_hard_stops, ::test_unavailable_backend_hard_stops]
  status: implemented_and_verified
  evidence: With no available trusted backend, run_candidate raises HardStop; never falls back to in-process exec.

REQ-SEC-005 (HARD):
  implementation_files: [eos/sandbox/runner.py (no eval/exec), eos/evolution/diversity.py:27 (ast.parse for features only)]
  verification_tests: [tests/sandbox/test_runner.py]
  status: implemented_and_verified
  evidence: The only execution paths are OS-level backends or the non-executing Fake; ast.parse is used solely for diversity features (does not execute code). No AST guard is called a sandbox (D-015).

REQ-SEC-006 (HARD):
  implementation_files: [eos/policies/engine.py, eos/schemas/strategy.py:41-52, eos/schemas/agent.py:52-78]
  verification_tests: [tests/policies/test_policy.py, "runtime proof (this audit)"]
  status: implemented_and_verified
  evidence: Authority matrix enforced — propose vs approve split; budget/sandbox/test-suite/holdout/paid-model/core-code are unreachable by mutation (not genome fields) and denied by the engine.

REQ-SEC-007 (HARD):
  implementation_files: [eos/policies/engine.py:19-51, eos/schemas/evolution.py:41-48 (PolicyDecision approved=False default)]
  verification_tests: [tests/policies/test_policy.py::test_protected_field_is_denied_default_deny]
  status: implemented_and_verified
  evidence: PolicyEngine is the sole approver/applier and defaults to deny.

REQ-SEC-008 (HARD):
  implementation_files: [eos/agents/worker.py (untrusted, NL no authority), eos/policies/engine.py (parses only structured schema), eos/evaluators/judge.py:89-95 (output filtered), eos/schemas/common.py:44 (extra='forbid' schema validation)]
  verification_tests: [tests/policies/test_policy.py, tests/evaluators/test_judge.py]
  status: implemented_and_verified
  evidence: Candidate NL has no control authority; policy parses only MutationProposal schema; judge output allowlist-filtered; all downstream data schema-validated first; candidates cannot trigger shell/tools.

REQ-SEC-009 (HARD):
  implementation_files: [eos/agents/worker.py:76-82, eos/schemas/candidate.py:18-26 (untrusted: Literal[True])]
  verification_tests: [tests/agents/test_worker.py]
  status: implemented_and_verified
  evidence: Worker marks every Candidate untrusted and never executes it (execution is the sandbox's job).

REQ-SEC-010 (HARD):
  implementation_files: [eos/storage/redaction.py, eos/schemas/trace.py:19-22,66-70, .gitignore]
  verification_tests: [tests/storage/test_store.py::test_trace_storage_redacts_secret_in_free_text, ::test_redact_scrubs_secret_keys_and_values, tests/schemas/test_validation.py::test_trace_rejects_secret_keys]
  status: implemented_and_verified
  evidence: Redaction scrubs secret keys + bearer/sk- values before write; TraceEvent rejects secret metadata keys; .gitignore excludes .env/*.secret (git check-ignore confirmed).

REQ-SEC-011 (HARD):
  implementation_files: [eos/providers/probe.py:24-50 (default-deny free-only), eos/core/resolver.py:73-77]
  verification_tests: [tests/core/test_resolver.py::test_non_free_hard_stops, ::test_undeterminable_pricing_hard_stops]
  status: implemented_and_verified
  evidence: Free-only is default-deny; undeterminable/paid pricing => resolver HardStop; no paid fallback path exists.
  notes: Logic verified deterministically; the live free-only check against the real endpoint is deferred (RB-2).
```

## REQ-BUDGET — Cost & Fairness

```yaml
REQ-BUDGET-001:
  implementation_files: [eos/schemas/trace.py:49-56, eos/schemas/agent.py:91-116, eos/core/budget_guard.py:56-63]
  verification_tests: [tests/storage/test_store.py::test_trace_persists_all_required_fields]
  status: partially_implemented
  evidence: Records monetary_cost, input/output tokens, request_count, retry_count, wall_clock, quota_metadata. MISSING peak_context_tokens and rate_limit_events named in v2 §7.
  notes: FINDING L-3.

REQ-BUDGET-002:
  implementation_files: [eos/schemas/experiment.py:17-46 (BudgetProfile, 6 fields), config/budget_profiles.yaml (small/medium/large)]
  verification_tests: [tests/schemas/test_validation.py::test_budget_profile_*, tests/sandbox/test_registry.py::test_budget_*]
  status: implemented_and_verified
  evidence: Schema has max_total_tokens/requests/wall_clock/retries/rounds/population_size; three profiles present; schema supports multiple profiles.

REQ-BUDGET-003:
  implementation_files: []
  verification_tests: []
  status: deferred_by_design
  evidence: Same-profile comparison across baselines is a Phase 7–8 concern; no baseline runner exists yet.

REQ-BUDGET-004 (HARD):
  implementation_files: [eos/core/budget_guard.py:24-54]
  verification_tests: [tests/e2e/test_vertical_slice.py::test_budget_hard_stop_on_requests]
  status: implemented_and_verified
  evidence: Exceeding tokens/requests/retries/rounds raises HardStop; wall-clock check coded (unexercised in slice, L-4).

REQ-BUDGET-005 (HARD):
  implementation_files: [eos/core/budget_guard.py:29-41 (retries counter), eos/core/orchestrator.py:64-67 (charges retries)]
  verification_tests: [tests/e2e/test_vertical_slice.py::test_budget_hard_stop_on_requests]
  status: partially_implemented
  evidence: Retry accounting is structurally supported (separate retries counter + max_retries), but never exercised with real retries (fake/replay have retry_count=0), and the "retry counts toward token & time" coupling depends on the caller including retry usage.
  notes: Structurally present; behavioral verification pending live retries.

REQ-BUDGET-006 (HARD):
  implementation_files: [eos/schemas/result.py:38-64 (offline result separate)]
  verification_tests: []
  status: deferred_by_design
  evidence: Offline holdout cost separation is Phase 7; no offline evaluator to accrue such cost.

REQ-BUDGET-007:
  implementation_files: [eos/core/budget_guard.py (strict >, no fuzzy compare)]
  verification_tests: [tests/e2e/test_vertical_slice.py::test_budget_hard_stop_on_requests]
  status: implemented_and_verified
  evidence: No "approximate budget" comparison exists; limits are strict; unused budget is not force-consumed.
```

## REQ-DATA — Data Models, Manifest, Trace, Storage

```yaml
REQ-DATA-001:
  implementation_files: [eos/schemas/*.py (all 28 models present)]
  verification_tests: [tests/schemas/test_serialization.py, test_immutability.py, test_validation.py, test_hashing.py, test_registry.py]
  status: implemented_and_verified
  evidence: All v2 §14 models exist with field types, immutability rules, and content_hash helpers.

REQ-DATA-002:
  implementation_files: [eos/schemas/experiment.py:49-67 (Draft, mutable), :94-125 (ResolvedExperimentManifest, frozen), eos/core/resolver.py]
  verification_tests: [tests/core/test_resolver.py::test_resolve_success_seals_free_only_manifest]
  status: implemented_and_verified
  evidence: Draft (mutable) -> Resolve -> sealed frozen manifest; draft and sealed representations are separate classes.

REQ-DATA-003:
  implementation_files: [eos/core/resolver.py:33-77]
  verification_tests: [tests/core/test_resolver.py]
  status: partially_implemented
  evidence: Resolve performs availability probe, no-silent-swap check, capability probe, free-only check, budget validation. But runtime-version detection, sandbox-backend detection, and task-set validation are passed in as parameters (runtime_hash/sandbox_backend/task_set_hash), not actively performed.
  notes: FINDING M-2.

REQ-DATA-004 (HARD):
  implementation_files: [eos/schemas/experiment.py:94 (FrozenModel), :119-125 (free_only_verified must be True)]
  verification_tests: [tests/core/test_resolver.py::test_sealed_manifest_is_immutable, tests/schemas/test_immutability.py, test_validation.py::test_sealed_manifest_requires_free_only]
  status: implemented_and_verified
  evidence: Sealed manifest is frozen (assignment raises); a model/budget/task/sandbox change requires a new construction (new Experiment). No silent update path.

REQ-DATA-005:
  implementation_files: [eos/providers/opencode.py:166-181 (None when unknown), eos/core/resolver.py:62-71 (unavailable list)]
  verification_tests: [tests/core/test_resolver.py::test_missing_metadata_recorded_unavailable, tests/providers/test_opencode.py::test_probe_missing_metadata_is_unavailable]
  status: implemented_and_verified
  evidence: Missing version/fingerprint/capabilities recorded as None/unavailable; Big Pickle identity never guessed.

REQ-DATA-006 (HARD):
  implementation_files: [eos/schemas/trace.py:25-70 (all §15 fields + secret-key guard), eos/storage/redaction.py]
  verification_tests: [tests/storage/test_store.py, tests/schemas/test_validation.py::test_trace_rejects_secret_keys]
  status: implemented_and_verified
  evidence: TraceEvent carries every required §15 field and rejects secret-bearing metadata keys; store redacts on write.

REQ-DATA-007:
  implementation_files: [eos/storage/store.py:20-55 (schema + append-only triggers), :80-141]
  verification_tests: [tests/storage/test_store.py::test_trace_is_append_only_no_update, ::test_trace_is_append_only_no_delete, ::test_latest_checkpoint_returns_most_recent_state]
  status: implemented_and_verified
  evidence: SQLite store; trace_events append-only enforced by BEFORE UPDATE/DELETE triggers (RAISE ABORT); records + round_states persist entities and checkpoints.
  notes: Persists a generic 'records' table + trace + round_states rather than one physical table per entity — acceptable per D-013 (SQLite state store).

REQ-DATA-008:
  implementation_files: [eos/providers/base.py:89-109 (generate/probe/healthcheck), :76-86 (live no-cache), eos/providers/fake.py, stub.py, replay.py, opencode.py]
  verification_tests: [tests/providers/test_adapters.py, tests/providers/test_opencode.py]
  status: implemented_and_verified
  evidence: Adapter interface generate/probe/healthcheck with Fake/Stub/Replay/Live; AdapterConfig forbids response cache in live mode; OpenCodeAdapter defaults adapter_mode=live.

REQ-DATA-009 (HARD):
  implementation_files: [eos/providers/base.py:92-93,112-118 (FORMAL_BENCHMARK_CAPABLE + assert), eos/providers/replay.py:28 (False), eos/providers/opencode.py:71 (True)]
  verification_tests: [tests/providers/test_adapters.py::test_replay_is_deterministic, ::test_replay_*]
  status: implemented_not_verified
  evidence: The guard exists — only a Live adapter is formal-benchmark-capable; Replay refuses. But no benchmark code actually calls assert_formal_benchmark_capable yet (Phase 7), so the guard is present but not exercised in a real benchmark path.
  notes: Guard correctness is unit-covered; end-to-end benchmark enforcement is Phase 7.

REQ-DATA-010 (HARD):
  implementation_files: [eos/schemas/agent.py:52-78 (ContextPolicy matrix validators)]
  verification_tests: [tests/schemas/test_validation.py::test_context_policy_holdout_*, ::test_runtime_suite_forbids_holdout_ref]
  status: implemented_and_verified
  evidence: Private source never visible; holdout source/result only for OFFLINE consumer; judge cannot see agent identity — all enforced by ContextPolicy model validators.
```

---

## Traceability conclusion

- **No requirement is `missing`.** Every one of the 49 has at least a schema/partial implementation.
- **34 are `implemented_and_verified`** with concrete code + passing tests (several additionally confirmed by first-person runtime proofs).
- The **`partially_implemented` set (6)** is the substantive to-do list within scope: the two-round no-improvement early stop (EVO-007), holdout-overlap enforcement (EVAL-002, needs real suites), full budget-field capture (BUDGET-001) and retry accounting (BUDGET-005), and active resolve-time detection (DATA-003).
- The **`deferred_by_design` set (7)** is entirely Phase 7–9 (offline evaluator, baselines, budget parity, offline cost) — legitimately out of scope for EOS-001…EOS-012 and not falsely claimed complete anywhere.
- The two **`implemented_not_verified`** items (SEC-003 sandbox isolation, DATA-009 benchmark guard) are the live-gate story, tracked as RB-1/RB-2.

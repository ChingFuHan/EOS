# EOS Requirements

> **Task Card**: EOS-002 — Stable requirement and decision identifiers
> **Baseline**: `EOS_MVP_Engineering_Plan_v2.md` (cited as `v2 §N`); technical constraints in `eos_mvp_prompt_merged_big_pickle.md` (cited as `merged §N`)
> **Generated**: 2026-07-24
> **Purpose**: Convert the Plan's hard rules into **stable, unique Requirement IDs** so later code and tests reference IDs rather than volatile section numbers (v2 §21 Phase 0 acceptance).

## Conventions
- ID form: `REQ-<CATEGORY>-<NNN>`, zero-padded, never reused or renumbered. Retire with a `~~strikethrough~~` + note; do not recycle numbers.
- Categories: **EVO** (evolution), **EVAL** (evaluation & test isolation), **SEC** (security & authority), **BUDGET** (cost & fairness), **DATA** (data models, manifest, trace, storage).
- Each requirement lists the enforcing Task Card(s) so traceability runs both ways.
- "Hard" requirements (may not be relaxed) are marked **🔒**. These correspond to the non-relaxable rules in the standing goal (free-only, sandbox isolation, sealed-holdout isolation, budget hard limits, mutation allowlist, trace secret protection).

---

## REQ-EVO — Evolution

| ID | Requirement | Source | Enforced by |
|---|---|---|---|
| REQ-EVO-001 | The evolution individual is an `ExecutionStrategy`, not candidate answer text. | D-005, v2 §9.1 | EOS-003, EOS-011 |
| REQ-EVO-002 | MVP performs **Task-level Evolution only**; no cross-task meta-evolution. | D-006, v2 §3.2, §9 | EOS-011, EOS-012 |
| REQ-EVO-003 | Cross-task history is offline-analysis only and never auto-modifies the next run. | D-007, v2 §13 | EOS-011 |
| REQ-EVO-004 | Each strategy carries a Genome (`genome_id`, `parent_genome_ids`, role_set, prompt_versions, context_policy, task_decomposition, workflow_steps, revision_policy, generation_parameters, model_assignments). | v2 §9.2 | EOS-003 |
| REQ-EVO-005 | Population is fixed at 3 (elite 1, diversity survivor 1, mutation child 1). | v2 §9.4 | EOS-011 |
| REQ-EVO-006 🔒 | Selection follows the fixed 7-step algorithm exactly; agents must not invent selection rules. | v2 §10 | EOS-011 |
| REQ-EVO-007 | All-failed fallback: keep the least-failed candidate, generate 2 distinct mutation children, early-stop after 2 consecutive no-improvement rounds. | v2 §10 | EOS-011 |
| REQ-EVO-008 | Diversity Metric v1 uses `ast_node_histogram`, `algorithmic_pattern_tags`, `code_length_bucket`, `control_flow_shape`, `failure_category_vector`; used for tie-break / survivor only, never overriding correctness. | v2 §10.1 | EOS-011 |
| REQ-EVO-009 🔒 | Mutation is limited to the allowlist (9 ops); the forbidden list (core code, budget, safety, sandbox, test suite, trace rules, holdout read, paid-model switch) is always rejected. | v2 §9.5 | EOS-011 |
| REQ-EVO-010 🔒 | Mutation may be **proposed** by an LLM but **approved** only by the deterministic Policy Engine. | D-011, v2 §11.10 | EOS-011 |

---

## REQ-EVAL — Evaluation & Test Isolation

| ID | Requirement | Source | Enforced by |
|---|---|---|---|
| REQ-EVAL-001 🔒 | Three test layers exist: Public, In-loop Private, Sealed Holdout. | v2 §5 | EOS-004, EOS-009, EOS-012 |
| REQ-EVAL-002 | Public tests are worker-visible; they must not be the final quality conclusion and must not overlap the holdout. | v2 §5.1 | EOS-009 |
| REQ-EVAL-003 🔒 | In-loop private tests: the worker cannot read test source; only a limited summary is returned (`passed_count`, `failed_count`, `failure_categories`, `resource_violations`). | v2 §5.2 | EOS-009 |
| REQ-EVAL-004 🔒 | Private feedback must NOT return test source, full assertions, hidden input/output, or holdout results. | v2 §5.2 | EOS-009 |
| REQ-EVAL-005 🔒 | Sealed holdout is executed only by the independent Offline Evaluator; the run must never obtain its file path. | D-010, v2 §5.3 | EOS-012, Phase 7 |
| REQ-EVAL-006 🔒 | Holdout runs in a different process / permission boundary; results never flow back into the same run. | v2 §5.3 | Phase 7 |
| REQ-EVAL-007 🔒 | `sealed_holdout_suite_ref` exists only in the Offline Evaluation Manifest, never in the Runtime Manifest. | v2 §5.4 | EOS-003, EOS-006 |
| REQ-EVAL-008 | The Deterministic Evaluator is the primary selection basis. | D-008, v2 §11.7 | EOS-009, EOS-011 |
| REQ-EVAL-009 🔒 | The In-loop Judge sees anonymized candidates in randomized order, knows neither provider nor role, cannot read holdout, and emits no single aggregate score. | v2 §11.8 | EOS-010 |
| REQ-EVAL-010 🔒 | The In-loop Judge and the Offline Evaluator are fully isolated. | D-009, v2 §5, §11.12 | EOS-010, Phase 7 |
| REQ-EVAL-011 | The Offline Evaluator uses a separate manifest and permissions, produces the benchmark result, and returns no data to the run. | v2 §11.12 | Phase 7 |

---

## REQ-SEC — Security & Authority

| ID | Requirement | Source | Enforced by |
|---|---|---|---|
| REQ-SEC-001 🔒 | No arbitrary shell `test_command`; only a structured `test_runner` referencing a registered `runner_id`. | D-014, v2 §12.1 | EOS-004 |
| REQ-SEC-002 🔒 | `runner_id` must exist in the local runner registry; unknown ids are rejected. | v2 §12.1 | EOS-004 |
| REQ-SEC-003 🔒 | Untrusted candidate code runs only in a Linux VM / container sandbox: no network, read-only base FS, temp workdir, CPU/memory/process/time limits, no secrets, fixed Python, fixed deps, allowlisted runner. | D-016, v2 §11.6 | EOS-008 |
| REQ-SEC-004 🔒 | With no trusted sandbox backend, do not run arbitrary Python — Hard Stop. | v2 §11.6, §17.1 | EOS-008 |
| REQ-SEC-005 🔒 | An AST guard must never be presented as a sandbox. | D-015, v2 §11.6, §3.2 | EOS-008 |
| REQ-SEC-006 🔒 | The Authority Matrix is enforced for propose/approve mutation, modify budget/sandbox/test-suite, read holdout, switch paid model, modify core code. | v2 §12.2 | EOS-011 |
| REQ-SEC-007 🔒 | The Policy Engine is the only module that approves and applies a mutation; it defaults to deny. | v2 §11.10 | EOS-011 |
| REQ-SEC-008 🔒 | Prompt-injection defenses: candidate natural language has no control authority; the Policy Engine parses only the structured mutation schema; candidates cannot trigger shell/tools; judge output cannot change the system; all downstream data is schema-validated first. | v2 §12.3 | EOS-009, EOS-010, EOS-011 |
| REQ-SEC-009 🔒 | The Worker marks each candidate untrusted and must not execute it directly. | v2 §11.5 | EOS-009 |
| REQ-SEC-010 🔒 | No secrets are committed or written to the trace. | v2 §8, §15 | EOS-007 |
| REQ-SEC-011 🔒 | Free-only model policy: if Big Pickle is unavailable or not free, Hard Stop — no paid fallback. | D-017, v2 §8, §17.1 | EOS-006 |

---

## REQ-BUDGET — Cost & Fairness

| ID | Requirement | Source | Enforced by |
|---|---|---|---|
| REQ-BUDGET-001 | Every run records `monetary_cost`, input/output/total tokens, `request_count`, `retry_count`, `wall_clock_seconds`, `peak_context_tokens`, `rate_limit_events`, `provider_quota_metadata`. | v2 §7 | EOS-007, EOS-012 |
| REQ-BUDGET-002 | Budget profile schema fields: `max_total_tokens`, `max_requests`, `max_wall_clock_seconds`, `max_retries`, `max_rounds`, `max_population_size`; schema supports multiple profiles (Small/Medium/Large); the MVP pilot may implement Medium only. | v2 §7.1 | EOS-004 |
| REQ-BUDGET-003 | All baselines and EOS are compared under the same Budget Profile, Provider Snapshot, and Repetition Count. | v2 §7.1, §18 | Phase 7–8 |
| REQ-BUDGET-004 🔒 | Exceeding any hard limit causes the run to fail / Hard Stop. | v2 §7.2, §17.1 | EOS-012 |
| REQ-BUDGET-005 🔒 | A retry counts toward request, token, and time budgets. | v2 §7.2 | EOS-012 |
| REQ-BUDGET-006 🔒 | Offline holdout cost is recorded separately (not in the in-loop budget); strong-model reference cost is shown separately. | v2 §7.2 | Phase 7 |
| REQ-BUDGET-007 | No "approximate budget" fuzzy comparison; unused budget is not force-wasted. | v2 §7.2 | Phase 7–8 |

---

## REQ-DATA — Data Models, Manifest, Trace, Storage

| ID | Requirement | Source | Enforced by |
|---|---|---|---|
| REQ-DATA-001 | Implement the core Pydantic models listed in v2 §14; each defines field types, necessity, creator, reader, agent-mutability, lifecycle, and hash/version rules. | v2 §14 | EOS-003 |
| REQ-DATA-002 | Manifest lifecycle Draft → Resolve → Seal, with draft and sealed representations separated. | v2 §6 | EOS-006 |
| REQ-DATA-003 | Resolve performs provider availability probe, capability probe, free-only check, runtime-version detection, sandbox-backend detection, task-set validation, budget validation. | v2 §6.2 | EOS-006 |
| REQ-DATA-004 🔒 | A Sealed Manifest is immutable; any model/budget/task/sandbox change requires a new Experiment; no silent manifest update. | v2 §6.4 | EOS-006 |
| REQ-DATA-005 | Missing provider metadata is recorded as `unavailable`; the Big Pickle underlying identity must not be guessed. | v2 §6.4, §8 | EOS-006 |
| REQ-DATA-006 🔒 | The trace carries all required fields (v2 §15) and contains no secrets. | v2 §15 | EOS-007 |
| REQ-DATA-007 | SQLite is the local state and append-only trace store persisting the listed entities. | D-013, v2 §11.13 | EOS-007 |
| REQ-DATA-008 | The Model Adapter interface is `generate`/`probe`/`healthcheck` with Fake/Stub/Replay/Live modes; Live defaults to `adapter_mode: live`, `allow_response_cache: false`. | v2 §11.4 | EOS-005, EOS-006 |
| REQ-DATA-009 🔒 | A formal benchmark must use the Live Adapter; the Replay Adapter is only for test/regression. | D-018, v2 §11.4, §23.8 | Phase 7–9 |
| REQ-DATA-010 🔒 | The Context/Memory policy matrix is enforced (visibility of requirement, public tests, other candidates, agent identity, private summary/source, holdout source/result, offline result). | v2 §13 | EOS-009, EOS-010, EOS-012 |

---

## Coverage note
These IDs cover the non-relaxable rules the standing goal enumerates: free-only (REQ-SEC-011), sandbox isolation (REQ-SEC-003/004/005), sealed-holdout isolation (REQ-EVAL-005/006/007), budget hard limits (REQ-BUDGET-004/005), mutation allowlist (REQ-EVO-009/010, REQ-SEC-007), and trace secret protection (REQ-SEC-010, REQ-DATA-006). Additional Plan detail (state machine v2 §16, stop conditions v2 §17, baselines v2 §18, benchmark plan v2 §19) is enforced through the cards above and tracked in `docs/gap_analysis.md`; new IDs will be appended if later cards need finer references.

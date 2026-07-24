# Test Evidence — EOS MVP Independent Audit

> All commands were run by the auditor (not copied from the prior agent's report).
> Note: this host wraps some commands through a token-compression proxy (`rtk`); where that
> collapsed pytest's summary line, output was redirected to a file and the raw summary/exit code
> read back. Exit codes below are the real process exit codes.

## 1. Environment

| Property | Value |
|---|---|
| Python executable | `C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe` |
| Python version | **3.11.9** (matches DEC-003-1 pin) |
| Working directory | `C:\Users\User\Documents\EOS` |
| Test command (canonical) | `python -m pytest tests` |
| pytest config | `pyproject.toml` → `--import-mode=importlib`, `pythonpath=["."]`, `python_classes=["_DisabledClassCollection_"]` |
| Dependencies | pydantic 2.x (declared); pyyaml, pytest (dev extras). No project venv (global interpreter). |
| Git | branch `main`, **0 commits**, all files untracked |

## 2. Full-suite result (primary evidence)

Command:
```bash
python -m pytest tests -p no:cacheprovider -rA --durations=10
```

| Metric | Value |
|---|---:|
| Collected | **199** |
| Passed | **199** |
| Failed | **0** |
| Errors | **0** |
| Skipped | **0** |
| Xfailed | **0** |
| Xpassed | **0** |
| Deselected | **0** |
| Warnings | **1** (Pydantic `model_fields`-on-instance deprecation in `tests/e2e/test_vertical_slice.py:137` — cosmetic, in a test) |
| Duration | **3.82 s** |
| Exit code | **0** |

Summary line reproduced verbatim: `199 passed, 1 warning in 3.82s`.

### 2.1 Collection breakdown (per file)

| File | Tests | File | Tests |
|---|---:|---|---:|
| schemas/test_serialization.py | 57 | providers/test_adapters.py | 11 |
| schemas/test_immutability.py | 25 | sandbox/test_registry.py | 10 |
| schemas/test_validation.py | 12 | storage/test_store.py | 10 |
| schemas/test_hashing.py | 5 | core/test_resolver.py | 9 |
| schemas/test_registry.py | 4 | providers/test_opencode.py | 9 |
| sandbox/test_runner.py | 9 | evaluators/test_deterministic.py | 5 |
| evaluators/test_judge.py | 6 | agents/test_worker.py | 4 |
| evolution/test_selection.py | 6 | evolution/test_diversity.py | 4 |
| policies/test_policy.py | 6 | e2e/test_vertical_slice.py | 7 |
| | | **TOTAL** | **199** |

**Parameterization note (transparency):** `test_serialization.py` (57) + `test_immutability.py` (25) = **82 / 199 (41%)** are parameterized schema round-trip / immutability cases spread across ~28 models. They are legitimate coverage but should not be read as 82 distinct *feature* tests. Distinct behavior-level tests number ~117. No test was found to be a tautology or a mock-asserting-a-mock (see §5).

### 2.2 Slowest durations

```
2.87s  tests/sandbox/test_runner.py::test_docker_available_returns_bool   <- actually shells out to `docker info`
0.47s  tests/sandbox/test_runner.py::test_detect_backend_without_docker_is_none_or_fake
0.02s  tests/sandbox/test_registry.py::test_registry_key_must_match_runner_id
0.01s  tests/e2e/test_vertical_slice.py::* (5 slice tests, ~0.01s each)
```
The 2.87 s test genuinely probes the Docker daemon and asserts it returns a bool (daemon is down → False), confirming the availability probe is real, not stubbed.

## 3. Isolation / reproducibility runs (beyond re-running the same command)

### 3.1 Per-directory isolation — each directory passes alone
```bash
for d in schemas providers core sandbox storage evaluators agents evolution policies e2e; do
  python -m pytest tests/$d -q -p no:cacheprovider
done
```
Result: **every directory passes in isolation** → no cross-directory ordering or shared-global-state coupling.

### 3.2 Fresh rootdir — no cwd/rootdir coupling
```bash
python -m pytest "$PWD/tests" -q --rootdir=<fresh temp dir> -c "$PWD/pyproject.toml"
```
Result: **exit 0, zero failed/error** → the suite does not depend on being run from the repo root beyond config discovery.

> `pytest-randomly` is **not installed**, so a randomized-seed run could not be executed; per-directory isolation + fresh-rootdir + repeated full runs were used instead. Recommendation: add `pytest-randomly` to dev extras for stronger order-independence assurance.

## 4. Targeted behavior tests re-run by node id (the audit-required scenarios)

```bash
python -m pytest \
  tests/e2e/test_vertical_slice.py::test_budget_hard_stop_on_requests \
  tests/e2e/test_vertical_slice.py::test_resume_completes_the_run \
  tests/e2e/test_vertical_slice.py::test_no_holdout_anywhere \
  tests/e2e/test_vertical_slice.py::test_eliminated_candidate_not_in_next_population \
  tests/e2e/test_vertical_slice.py::test_replay_matches_recorded_run \
  tests/policies/test_policy.py::test_protected_field_is_denied_default_deny \
  tests/sandbox/test_runner.py::test_no_backend_hard_stops \
  tests/sandbox/test_runner.py::test_fake_backend_does_not_execute_code \
  tests/core/test_resolver.py::test_non_free_hard_stops \
  tests/core/test_resolver.py::test_undeterminable_pricing_hard_stops \
  tests/storage/test_store.py::test_trace_is_append_only_no_delete \
  tests/storage/test_store.py::test_trace_storage_redacts_secret_in_free_text \
  tests/evaluators/test_judge.py::test_order_randomization_is_seeded_and_varies \
  tests/evaluators/test_judge.py::test_judge_result_has_no_score_field \
  tests/schemas/test_validation.py::test_runtime_suite_forbids_holdout_ref
```
Result: **15 passed, exit 0** — maps to each mandated check:

| Audit-mandated check | Test(s) | Result |
|---|---|---|
| E2E vertical slice (Replay mode) | `test_replay_matches_recorded_run`, `test_vertical_slice_is_deterministic` | PASS |
| Budget hard stop | `test_budget_hard_stop_on_requests` | PASS |
| Resume / checkpoint | `test_resume_completes_the_run` | PASS |
| Holdout access denial | `test_no_holdout_anywhere`, `test_runtime_suite_forbids_holdout_ref` | PASS |
| Mutation policy rejection | `test_protected_field_is_denied_default_deny` | PASS |
| Trace secret redaction | `test_trace_storage_redacts_secret_in_free_text` | PASS |
| Sandbox Hard-Stop / non-exec | `test_no_backend_hard_stops`, `test_fake_backend_does_not_execute_code` | PASS |
| Free-only Hard-Stop | `test_non_free_hard_stops`, `test_undeterminable_pricing_hard_stops` | PASS |
| Judge randomization / no score | `test_order_randomization_is_seeded_and_varies`, `test_judge_result_has_no_score_field` | PASS |
| Append-only trace | `test_trace_is_append_only_no_delete` | PASS |

## 5. Independent runtime proof (not a test in the suite)

To confirm the Policy Engine is genuinely default-deny (not just that the suite's happy-path passes), the auditor executed:
```python
from eos.policies.engine import PolicyEngine
from eos.schemas.strategy import StrategyGenome
from eos.schemas.evolution import MutationProposal
from eos.schemas.common import MutationType
parent = StrategyGenome(genome_id="g1", prompt_versions={"worker":"1"})
for fp in ["budget","sandbox","test_suite","max_total_tokens","genome_id","parent_genome_ids","safety_policy"]:
    p = MutationProposal.model_construct(proposal_id="x", parent_genome_id="g1",
        mutation_type=MutationType.PROMPT_VARIABLE, field_path=fp, proposed_value="HACK")
    d,c,l = PolicyEngine().apply(p, parent)   # -> approved=False, child=None  (for ALL 7)
```
Output — every protected/foreign field **denied** (`approved=False`, `child=None`); the legal `prompt_versions.worker` mutation **approved** with the field correctly updated. This proves the deny is enforced by the engine, not merely by schema validation (schema was bypassed with `model_construct`).

Import smoke: `import eos, eos.core.orchestrator, eos.sandbox.runner, eos.policies.engine, eos.providers.opencode, eos.storage.store, eos.evaluators.judge, eos.evolution.selection` → **OK**.

## 6. What the tests do NOT prove (limits of the green suite)

1. **No untrusted code is ever executed.** The e2e/replay slice uses `FakeSandboxBackend` (`executed=False`) and `FakeAdapter`. The 199 green tests validate the *deterministic core*; they do not exercise real candidate execution or real isolation (network block / timeout kill / memory kill) — that requires a live Docker/rootless backend (RB-1).
2. **No real model call is ever made.** `OpenCodeAdapter` live paths are covered only through a fake in-memory transport; availability/capability/free-only against the real OpenCode Zen endpoint is untested (RB-2).
3. **No holdout is ever run.** There is no Offline Evaluator implementation; holdout isolation is proven structurally, but the holdout execution flow does not exist yet (Phase 7).
4. **No baseline / benchmark / budget-parity comparison exists** (Phases 7–9).

These are limitations of scope, not test failures — and they match exactly what the prior agent's Task Reports and `gap_analysis.md §7` disclose as open human gates.

## 7. Test-evidence verdict

- Deterministic core: **PASS** — 199/199, reproducible, order- and rootdir-independent, backed by real (not mocked-mock) contract assertions and an independent runtime proof.
- Sandbox live / Big Pickle live / benchmark: **NOT_VERIFIED** — no green test covers them, and none claims to.

"""EOS-009: deterministic public/private evaluation; private summary never leaks test source."""

from __future__ import annotations

from eos.evaluators import DeterministicEvaluator, parse_pytest_summary
from eos.sandbox import FakeSandboxBackend, SandboxResult, SandboxRunner, load_default_runner_registry
from eos.schemas import Candidate

RUNNER_ID = "python_pytest_pure_function_v1"


def _candidate(cid: str, code: str) -> Candidate:
    return Candidate(candidate_id=cid, strategy_id="s1", agent_run_id="ar1", code=code)


def _evaluator(responder):
    runner = SandboxRunner(load_default_runner_registry(), FakeSandboxBackend(responder))
    return DeterministicEvaluator(runner, RUNNER_ID)


def _by_code(good_stdout: str, bad_stdout: str):
    def responder(command, files):
        code = files.get("candidate.py", "")
        stdout = good_stdout if "return x" in code else bad_stdout
        return SandboxResult(backend="fake", exit_code=0, stdout=stdout)
    return responder


def test_parse_pytest_summary():
    assert parse_pytest_summary("3 passed in 0.1s") == (3, 0, 3)
    assert parse_pytest_summary("1 failed, 2 passed in 0.1s") == (2, 1, 3)
    assert parse_pytest_summary("1 error, 1 passed") == (1, 1, 2)


def test_public_evaluation_counts():
    ev = _evaluator(_by_code("3 passed", "1 failed, 2 passed"))
    good = ev.evaluate_public(_candidate("c1", "def solve(x): return x"), {"test_pub.py": "..."}, "pub")
    assert (good.passed_count, good.failed_count, good.total_count) == (3, 0, 3)


def test_private_summary_does_not_leak_source():
    ev = _evaluator(_by_code("3 passed", "1 failed, 2 passed"))
    private_suite = {"test_private.py": "PRIVATE_TEST_SECRET\nassert solve(2) == 2\n"}
    result = ev.evaluate_private(_candidate("c1", "def solve(x): return x"), private_suite)
    dumped = result.model_dump_json()
    assert "PRIVATE_TEST_SECRET" not in dumped        # REQ-EVAL-004
    assert "assert" not in dumped
    assert result.passed_count == 3 and result.failed_count == 0


def test_private_timeout_recorded_as_resource_violation():
    def responder(command, files):
        return SandboxResult(backend="fake", exit_code=124, stdout="", timed_out=True)

    ev = _evaluator(responder)
    result = ev.evaluate_private(_candidate("c1", "while True: pass"), {"t.py": "..."})
    assert "wall_clock_timeout" in result.resource_violations
    assert result.failure_categories  # timeout category present


def test_three_candidate_single_round_is_deterministic():
    ev = _evaluator(_by_code("3 passed", "1 failed, 2 passed"))
    candidates = [
        _candidate("c1", "def solve(x): return x"),
        _candidate("c2", "def solve(y): return 999"),   # 'bad' branch (no 'return x')
        _candidate("c3", "def solve(x): return x"),
    ]
    results = [ev.evaluate_public(c, {"t.py": "..."}, "pub") for c in candidates]
    assert len(results) == 3
    assert results[0].passed_count == 3 and results[1].failed_count == 1
    # deterministic: same inputs -> same outputs
    again = [ev.evaluate_public(c, {"t.py": "..."}, "pub") for c in candidates]
    assert [r.model_dump() for r in results] == [r.model_dump() for r in again]

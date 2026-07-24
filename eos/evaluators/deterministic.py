"""Deterministic evaluator (EOS-009; v2 §5.1-§5.2, §11.7).

Runs public and private tests for a candidate via the trusted sandbox runner. Public results may
carry detail; **private** results return ONLY a limited summary — counts, coarse failure
categories, resource violations — and NEVER the test source, assertions, hidden IO, or holdout
(REQ-EVAL-003/004). The evaluator does not execute code itself; it delegates to the sandbox.
"""

from __future__ import annotations

import re

from eos.schemas.candidate import Candidate, PrivateTestResult, PublicTestResult
from eos.schemas.common import FailureCategory

_PASSED = re.compile(r"(\d+) passed")
_FAILED = re.compile(r"(\d+) failed")
_ERROR = re.compile(r"(\d+) error")


def parse_pytest_summary(stdout: str) -> tuple[int, int, int]:
    """Return (passed, failed_or_error, total) parsed from a pytest summary line."""
    passed = int(m.group(1)) if (m := _PASSED.search(stdout)) else 0
    failed = int(m.group(1)) if (m := _FAILED.search(stdout)) else 0
    errored = int(m.group(1)) if (m := _ERROR.search(stdout)) else 0
    bad = failed + errored
    return passed, bad, passed + bad


def classify_failures(stdout: str, timed_out: bool) -> list[FailureCategory]:
    """Coarse failure categories from generic markers only — never from assertion text/source."""
    if timed_out:
        return [FailureCategory.TIMEOUT]
    cats: list[FailureCategory] = []
    if "TypeError" in stdout:
        cats.append(FailureCategory.TYPE_MISMATCH)
    if "Error" in stdout and "TypeError" not in stdout:
        cats.append(FailureCategory.EXCEPTION)
    if not cats:
        cats.append(FailureCategory.WRONG_ANSWER)
    return cats


class DeterministicEvaluator:
    """Executes public/private suites via the sandbox and summarizes results."""

    def __init__(self, sandbox_runner, runner_id: str) -> None:
        self.sandbox_runner = sandbox_runner
        self.runner_id = runner_id

    def _run(self, candidate: Candidate, suite_files: dict[str, str]):
        files = {"candidate.py": candidate.code, **suite_files}
        return self.sandbox_runner.run_candidate(self.runner_id, files)

    def evaluate_public(
        self, candidate: Candidate, suite_files: dict[str, str], suite_ref: str
    ) -> PublicTestResult:
        result = self._run(candidate, suite_files)
        passed, bad, total = parse_pytest_summary(result.stdout)
        return PublicTestResult(
            candidate_id=candidate.candidate_id,
            suite_ref=suite_ref,
            passed_count=passed,
            failed_count=bad,
            total_count=total,
        )

    def evaluate_private(
        self, candidate: Candidate, suite_files: dict[str, str]
    ) -> PrivateTestResult:
        result = self._run(candidate, suite_files)
        passed, bad, _ = parse_pytest_summary(result.stdout)
        categories = classify_failures(result.stdout, result.timed_out) if bad or result.timed_out else []
        violations = ["wall_clock_timeout"] if result.timed_out else []
        # NOTE: suite_files (private source) is intentionally NOT referenced in the returned summary.
        return PrivateTestResult(
            candidate_id=candidate.candidate_id,
            passed_count=passed,
            failed_count=bad,
            failure_categories=categories,
            resource_violations=violations,
        )

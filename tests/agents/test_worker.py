"""EOS-009: worker builds context-isolated request, produces untrusted candidate, never executes."""

from __future__ import annotations

from eos.agents import WorkerRuntime, build_worker_messages, parse_candidate
from eos.providers import FakeAdapter
from eos.schemas import (
    AgentProfile,
    AgentRole,
    ContextPolicy,
    ModelSpec,
    PromptSpec,
    Task,
    TestRunnerSpec,
)

RUNNER = TestRunnerSpec(runner_id="python_pytest_pure_function_v1", runtime_profile_id="py311_v1")
TASK = Task(
    task_id="t1", prompt="Return the input unchanged.",
    public_suite_ref="pub", in_loop_private_suite_ref="priv", test_runner=RUNNER, entrypoint="solve",
)
WORKER_POLICY = ContextPolicy(consumer="worker", can_see_requirement=True, can_see_public_tests=True)


def _profile():
    return AgentProfile(
        profile_id="ap1",
        role=AgentRole(role_id="worker", name="Worker"),
        prompt=PromptSpec(prompt_id="p", version="1", template="t"),
        model=ModelSpec(provider="opencode", model_id="big-pickle", adapter_mode="fake"),
        context_policy=WORKER_POLICY,
    )


def test_context_messages_include_public_exclude_private():
    msgs = build_worker_messages(TASK, public_examples="solve(2) -> 2", policy=WORKER_POLICY)
    blob = "\n".join(m.content for m in msgs)
    assert "Return the input unchanged." in blob    # requirement visible
    assert "solve(2) -> 2" in blob                   # public example visible
    assert "PRIVATE_TEST_SECRET" not in blob         # private never injected


def test_parse_candidate_extracts_code_block():
    assert parse_candidate("blah\n```python\ndef solve(x):\n    return x\n```\n") == "def solve(x):\n    return x"
    assert parse_candidate("def solve(x): return x") == "def solve(x): return x"


def test_worker_produces_untrusted_candidate():
    adapter = FakeAdapter(lambda req: "```python\ndef solve(x):\n    return x\n```")
    candidate, run = WorkerRuntime(adapter).run(TASK, _profile(), strategy_id="s1")
    assert candidate.untrusted is True                # REQ-SEC-009
    assert candidate.code == "def solve(x):\n    return x"
    assert candidate.strategy_id == "s1"
    assert run.strategy_id == "s1" and run.status == "completed"


def test_worker_does_not_execute_candidate():
    # A poison candidate that would raise if executed. Worker must NOT run it.
    adapter = FakeAdapter(lambda req: "```python\nraise RuntimeError('boom')\n```")
    candidate, _ = WorkerRuntime(adapter).run(TASK, _profile(), strategy_id="s1")
    assert "raise RuntimeError" in candidate.code     # returned as data, not executed

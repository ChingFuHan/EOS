"""Worker runtime (EOS-009; v2 §11.5).

The worker builds a request under the agent's context policy (requirement + public tests only —
never private test source or holdout), calls the model adapter, parses a candidate, and marks it
untrusted. It NEVER executes the candidate (REQ-SEC-009); execution is the sandbox's job.
"""

from __future__ import annotations

import re

from eos.providers.base import Message, ModelRequest
from eos.schemas.agent import AgentProfile, AgentRun
from eos.schemas.candidate import Candidate
from eos.schemas.common import compute_content_hash
from eos.schemas.task import Task

_CODE_BLOCK = re.compile(r"```(?:python)?\s*\n(.*?)```", re.DOTALL)


def parse_candidate(text: str) -> str:
    """Extract candidate code from a model response (first ```python block, else raw text)."""
    match = _CODE_BLOCK.search(text)
    return (match.group(1) if match else text).strip()


def build_worker_messages(task: Task, public_examples: str, policy) -> list[Message]:
    """Build worker messages honoring the context policy (v2 §13). Private/holdout never included."""
    parts: list[str] = []
    if policy.can_see_requirement:
        parts.append(f"Problem:\n{task.prompt}")
    if policy.can_see_public_tests and public_examples:
        parts.append(f"Public examples:\n{public_examples}")
    parts.append(f"Write a Python function named {task.entrypoint or 'solve'}. Return only code.")
    return [
        Message(role="system", content="You are a coding worker. Produce a correct Python function."),
        Message(role="user", content="\n\n".join(parts)),
    ]


class WorkerRuntime:
    """Turns a strategy/profile + task into an untrusted candidate (no execution)."""

    def __init__(self, adapter) -> None:
        self.adapter = adapter

    def run(
        self,
        task: Task,
        profile: AgentProfile,
        strategy_id: str,
        public_examples: str = "",
    ) -> tuple[Candidate, AgentRun]:
        messages = build_worker_messages(task, public_examples, profile.context_policy)
        request = ModelRequest(
            model_id=profile.model.model_id,
            messages=messages,
            generation_parameters=profile.model.generation_parameters,
        )
        response = self.adapter.generate(request)
        code = parse_candidate(response.text)

        digest = compute_content_hash({"code": code, "strategy_id": strategy_id})[:12]
        agent_run = AgentRun(
            agent_run_id=f"ar-{digest}",
            strategy_id=strategy_id,
            profile_id=profile.profile_id,
            adapter_mode=response.adapter_mode,
            input_tokens=response.input_tokens or 0,
            output_tokens=response.output_tokens or 0,
            request_count=response.request_count,
            retry_count=response.retry_count,
            latency_seconds=response.latency_seconds,
            status="completed",
        )
        candidate = Candidate(
            candidate_id=f"cand-{digest}",
            strategy_id=strategy_id,
            agent_run_id=agent_run.agent_run_id,
            code=code,
        )  # untrusted=True by default (REQ-SEC-009)
        return candidate, agent_run

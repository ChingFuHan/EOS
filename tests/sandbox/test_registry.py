"""EOS-004: budget profiles load & validate; runner registry rejects unknown/unsafe runners."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from eos.sandbox import (
    RegisteredRunner,
    RunnerRegistry,
    UnknownRunnerError,
    load_default_budget_profiles,
    load_default_runner_registry,
)
from eos.schemas import TestRunnerSpec


# --- Budget profiles --------------------------------------------------------

def test_budget_profiles_load():
    profiles = load_default_budget_profiles()
    assert set(profiles) == {"small_v1", "medium_v1", "large_v1"}


def test_medium_profile_matches_plan():
    p = load_default_budget_profiles()["medium_v1"]
    assert (p.max_total_tokens, p.max_requests, p.max_wall_clock_seconds) == (40000, 8, 180)
    assert (p.max_retries, p.max_rounds, p.max_population_size) == (2, 3, 3)


def test_all_profiles_fixed_population_size_three():
    for p in load_default_budget_profiles().values():
        assert p.max_population_size == 3  # v2 §9.4


# --- Runner registry --------------------------------------------------------

def test_registry_loads_trusted_runner():
    reg = load_default_runner_registry()
    assert "python_pytest_pure_function_v1" in reg
    runner = reg.get("python_pytest_pure_function_v1")
    assert runner.command[0] == "python"


def test_unknown_runner_is_rejected():
    reg = load_default_runner_registry()
    with pytest.raises(UnknownRunnerError):
        reg.get("does_not_exist")


def test_validate_task_runner_accepts_known_and_rejects_unknown():
    reg = load_default_runner_registry()
    ok = TestRunnerSpec(runner_id="python_pytest_pure_function_v1", runtime_profile_id="py311_v1")
    assert reg.validate_task_runner(ok).runner_id == "python_pytest_pure_function_v1"

    bad = TestRunnerSpec(runner_id="totally_unknown_runner", runtime_profile_id="py311_v1")
    with pytest.raises(UnknownRunnerError):
        reg.validate_task_runner(bad)


def test_runner_rejects_shell_command_arguments():
    # REQ-SEC-001: no arbitrary shell strings inside a runner command
    with pytest.raises(ValidationError):
        RegisteredRunner(
            runner_id="evil", language="python", runtime_version="3.11",
            command=["python", "-c", "import os; os.system('rm -rf /')"],
            resource_profile_id="x",
        )


def test_runner_rejects_non_allowlisted_executable():
    with pytest.raises(ValidationError):
        RegisteredRunner(
            runner_id="evil2", language="python", runtime_version="3.11",
            command=["bash", "-c", "ls"], resource_profile_id="x",
        )


def test_runner_rejects_empty_command():
    with pytest.raises(ValidationError):
        RegisteredRunner(
            runner_id="empty", language="python", runtime_version="3.11",
            command=[], resource_profile_id="x",
        )


def test_registry_key_must_match_runner_id(tmp_path):
    bad = tmp_path / "reg.yaml"
    bad.write_text(
        "runners:\n"
        "  alias_key:\n"
        "    runner_id: different_id\n"
        "    language: python\n"
        "    runtime_version: '3.11'\n"
        "    command: ['python', '-m', 'pytest']\n"
        "    resource_profile_id: x\n",
        encoding="utf-8",
    )
    from eos.sandbox import InvalidRunnerError

    with pytest.raises(InvalidRunnerError):
        RunnerRegistry.from_yaml(bad)

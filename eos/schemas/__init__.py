"""EOS core Pydantic schemas (v2 §14).

Re-exports every core model plus shared helpers/enums so callers can
``from eos.schemas import ExecutionStrategy`` etc.
"""

from __future__ import annotations

from .agent import (
    AgentProfile,
    AgentRole,
    AgentRun,
    ContextPolicy,
    ModelSpec,
    PromptSpec,
)
from .candidate import (
    Candidate,
    JudgeResult,
    PrivateTestResult,
    PublicTestResult,
)
from .common import (
    FIXED_DIVERSITY_SURVIVOR_COUNT,
    FIXED_ELITE_COUNT,
    FIXED_MUTATION_CHILD_COUNT,
    FIXED_POPULATION_SIZE,
    MUTATION_FIELD_MAP,
    AdapterMode,
    CandidateVisibility,
    ConsumerRole,
    EosModel,
    FailureCategory,
    FrozenModel,
    MutationType,
    canonical_json,
    compute_content_hash,
)
from .evolution import (
    EvolutionDecision,
    LineageRecord,
    MutationProposal,
    PolicyDecision,
    RoundState,
)
from .experiment import (
    BudgetProfile,
    ExperimentDraft,
    ModelCapability,
    ResolvedExperimentManifest,
)
from .result import FinalResult, OfflineEvaluationResult
from .strategy import ExecutionStrategy, Population, StrategyGenome
from .task import Task, TestRunnerSpec, TestSuiteSpec
from .trace import TraceEvent

# The 28 core models enumerated in v2 §14 (used by tests/schemas/test_registry.py).
CORE_MODELS: tuple[type[EosModel], ...] = (
    ExperimentDraft,
    ResolvedExperimentManifest,
    BudgetProfile,
    Task,
    TestSuiteSpec,
    TestRunnerSpec,
    AgentRole,
    AgentProfile,
    PromptSpec,
    ModelSpec,
    ModelCapability,
    ContextPolicy,
    AgentRun,
    Candidate,
    PublicTestResult,
    PrivateTestResult,
    JudgeResult,
    ExecutionStrategy,
    StrategyGenome,
    Population,
    MutationProposal,
    PolicyDecision,
    EvolutionDecision,
    LineageRecord,
    RoundState,
    FinalResult,
    OfflineEvaluationResult,
    TraceEvent,
)

__all__ = [
    # helpers / enums
    "EosModel",
    "FrozenModel",
    "canonical_json",
    "compute_content_hash",
    "AdapterMode",
    "FailureCategory",
    "CandidateVisibility",
    "ConsumerRole",
    "MutationType",
    "MUTATION_FIELD_MAP",
    "FIXED_POPULATION_SIZE",
    "FIXED_ELITE_COUNT",
    "FIXED_DIVERSITY_SURVIVOR_COUNT",
    "FIXED_MUTATION_CHILD_COUNT",
    # models
    "ExperimentDraft",
    "ResolvedExperimentManifest",
    "BudgetProfile",
    "Task",
    "TestSuiteSpec",
    "TestRunnerSpec",
    "AgentRole",
    "AgentProfile",
    "PromptSpec",
    "ModelSpec",
    "ModelCapability",
    "ContextPolicy",
    "AgentRun",
    "Candidate",
    "PublicTestResult",
    "PrivateTestResult",
    "JudgeResult",
    "ExecutionStrategy",
    "StrategyGenome",
    "Population",
    "MutationProposal",
    "PolicyDecision",
    "EvolutionDecision",
    "LineageRecord",
    "RoundState",
    "FinalResult",
    "OfflineEvaluationResult",
    "TraceEvent",
    "CORE_MODELS",
]

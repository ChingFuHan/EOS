# EOS MVP Engineering Plan v2

> **文件狀態**：Implementation Baseline
> **用途**：交由 Claude Code／OpenCode 等 Coding Agent 依階段實作。
> **專案**：Evolution Operating System（EOS）
> **主要模型**：`opencode/big-pickle`，經 OpenCode Zen 與抽象 Model Adapter 呼叫。
> **MVP 任務類型**：可在隔離環境中驗證的 Python 純函式程式題。
> **重要限制**：本文件定義的是 Task-level Evolution，不包含跨任務自動學習與 Meta-evolution。
> **實作規則**：依 Phase 與 Task Card 順序工作；每完成一張 Task Card，都必須執行測試、更新 Decision Log 與完成證據，不可跳階段一次生成整個系統。

---

# 1. Executive Summary

EOS 是一個受控的多模型演化實驗平台，用來驗證以下研究假設：

> 多個較弱、低成本或免費的語言模型，透過分工、程式驗證、選擇、變異與多輪策略演化，是否能在相同資源預算下，穩定優於單次回答、Self-refine、Best-of-N 與固定 Multi-agent Workflow。

MVP 不預設假設成立。

EOS 必須證明改善來自：

- 可追蹤的 Strategy Mutation
- Population Selection
- Deterministic Evidence
- 跨重複執行的一致改善

而不是只來自：

- 呼叫模型更多次
- 使用更多 Token
- 讓模型重寫同一份答案
- 事先看到最終評估測試
- 使用主觀 Judge 自我證明

MVP 固定使用程式碼任務，並將測試分成三層：

1. Public Tests：題目公開範例，Worker 可見。
2. In-loop Private Tests：演化流程使用，但不公開測試內容，只回傳有限摘要。
3. Sealed Holdout Tests：只供 Offline Evaluator 使用，結果不得回流同一次 Run。

EOS 的演化個體是 `ExecutionStrategy`，不是候選答案文字。每個策略具有可追蹤的 Genome、Parent、Mutation 與 Lineage。

---

# 2. 已定案決策

| ID | 決策 |
|---|---|
| D-001 | MVP 只處理 Python 純函式程式任務。 |
| D-002 | 第一階段主要模型為 `opencode/big-pickle`。 |
| D-003 | 第一階段允許 Worker、Critic、In-loop Judge 都使用同一模型。 |
| D-004 | 同一模型多實例不視為真正模型多樣性。 |
| D-005 | 演化個體為 `ExecutionStrategy`。 |
| D-006 | MVP 只做 Task-level Evolution。 |
| D-007 | 跨任務歷史只供離線分析，不自動修改下一個 Run。 |
| D-008 | Deterministic Evaluator 是主要選擇依據。 |
| D-009 | In-loop Judge 與 Offline Evaluator 完全隔離。 |
| D-010 | Sealed Holdout Tests 不得在演化期間被讀取或執行。 |
| D-011 | Mutation 只能由 LLM 提議，由 deterministic Policy Engine 批准。 |
| D-012 | MVP 使用同步／序列執行。 |
| D-013 | SQLite 作為本地狀態與 Trace Store。 |
| D-014 | 不使用任意使用者提供的 shell `test_command`。 |
| D-015 | 不把 AST 檢查當成安全 Sandbox。 |
| D-016 | 不可信程式碼只可在 Linux VM 或容器 Sandbox 執行。 |
| D-017 | Big Pickle 不可用或不再符合 free-only policy 時，實驗 Hard Stop。 |
| D-018 | 正式 Benchmark 必須使用 Live Adapter；Replay Adapter 只用於測試與回歸。 |

---

# 3. Goals and Non-Goals

## 3.1 Goals

MVP 必須做到：

- 端到端執行一個 Task-level Evolution Run。
- 生成、測試、選擇與變異多個 `ExecutionStrategy`。
- 保存完整 Strategy Genome 與 Parent/Child Lineage。
- 使用 Public、In-loop Private、Sealed Holdout 三層測試。
- 以 Deterministic Evidence 作為主要選擇依據。
- 使用匿名化 In-loop Judge 補充無法程式判定的維度。
- 執行 equal-budget baselines。
- 使用 Fake、Stub、Replay Adapter 確定性測試核心流程。
- 使用 Live Adapter 執行正式實驗。
- 保存 Token、Request、Latency、Retry 與模型可用性快照。
- 產出可重現、可審計的實驗報告。

## 3.2 Non-Goals

MVP 不做：

- 跨任務 Meta-evolution。
- 自動修改 EOS 核心程式碼。
- 自動更換 Manager、Judge 或組織架構。
- 永久個人記憶。
- Web UI。
- Daemon。
- 微服務。
- Message Queue。
- Kubernetes。
- 多機分散式 Population。
- 任意 shell 執行。
- 自動切換付費 Provider。
- 主觀創作或開放式散文 Benchmark。
- 將 AST 白名單宣稱為安全隔離環境。

---

# 4. Core Hypothesis

## 4.1 Null Hypothesis

`H0`：

> 在相同 Token、Request 與 Wall-clock Budget 下，EOS 相對最佳簡單 Baseline 沒有可重現的品質優勢。

## 4.2 Research Hypothesis

`H1`：

> Strategy Population、Selection、Policy-gated Mutation 與 Lineage 能在 equal-budget 下，穩定提升 hidden holdout pass rate，且改善不只是額外 Sampling 所造成。

## 4.3 需要實驗回答的問題

- EOS 是否優於 Best-of-N + deterministic tests？
- Strategy Mutation 是否比單純 Self-refine 有額外價值？
- 同一模型經不同 Prompt、Context 與 Role 是否產生實際行為差異？
- In-loop Judge 是否提供超越 deterministic tests 的有效訊號？
- 哪些 Mutation 類型真正提高成功率？
- 改善是否能跨題型與多次執行重現？

---

# 5. Experiment Test Isolation

## 5.1 Public Tests

Worker 可見。

用途：

- 解釋題目輸入輸出。
- 提供基本範例。
- 讓候選程式確認介面格式。

限制：

- 不得作為最終品質結論。
- 不得與 Sealed Holdout 重複。

## 5.2 In-loop Private Tests

演化流程可執行，但 Worker 不可讀取測試原始碼。

預設只回傳：

```yaml
private_test_feedback:
  passed_count:
  failed_count:
  failure_categories:
  resource_violations:
```

可選擇回傳有限錯誤類型，例如：

- wrong_answer
- timeout
- exception
- type_mismatch
- boundary_case_failure

不得回傳：

- 測試原始碼
- 完整 assertion
- 完整 hidden input/output
- Sealed Holdout 結果

用途：

- Selection
- Mutation Proposal
- Early Stop

## 5.3 Sealed Holdout Tests

只可由獨立 Offline Evaluator 執行。

規則：

- 演化 Run 不得取得其檔案路徑。
- Worker、Judge、Evolution Engine、Final Synthesizer 都不可讀取。
- Holdout 結果不得回流同一次 Run。
- Holdout 測試必須使用不同 Process 或不同權限邊界執行。
- Offline Evaluation 完成後才能產出正式 Benchmark 結論。

## 5.4 Test Suite Data Model

```yaml
test_suite:
  public_suite_ref:
  in_loop_private_suite_ref:
  sealed_holdout_suite_ref:
  runner_id:
  language:
  runtime_version:
  resource_profile:
```

`sealed_holdout_suite_ref` 只能存在於 Offline Evaluation Manifest，不得存在於 Runtime Manifest。

---

# 6. Experiment Manifest Lifecycle

原始 Draft 與正式封存 Manifest 必須分離。

## 6.1 Experiment Draft

由人或 CLI 建立：

```yaml
experiment_draft:
  experiment_name:
  desired_provider:
  desired_model_id:
  free_only:
  task_set_ref:
  budget_profile_ref:
  repetition_count:
  requested_capabilities:
```

此時尚未凍結。

## 6.2 Resolve Phase

執行：

- Provider availability probe
- Model capability probe
- Free-only policy check
- Runtime version detection
- Sandbox backend detection
- Task set validation
- Budget profile validation

## 6.3 Resolved Experiment Manifest

```yaml
resolved_manifest:
  experiment_id:
  provider:
  model_id:
  model_version:
  model_fingerprint:
  capability_snapshot:
  unavailable_capabilities:
  availability_snapshot_at:
  pricing_snapshot:
  free_only_verified:
  task_set_hash:
  runtime_hash:
  sandbox_backend:
  budget_profile:
  baselines:
  repetition_count:
  created_at:
  sealed_at:
```

完成 Resolve 後才 Seal。

## 6.4 Manifest Rules

- Sealed Manifest 不可修改。
- 任何模型、Budget、Task Set 或 Sandbox 變更都必須建立新 Experiment。
- 不得在 Run 中靜默更新 Manifest。
- Provider metadata 缺失時記為 `unavailable`。
- 不得推測 Big Pickle 底層模型身分。

---

# 7. Cost and Equal-budget Definition

免費不等於零成本。

每個 Run 必須記錄：

- monetary_cost
- input_tokens
- output_tokens
- total_tokens
- request_count
- retry_count
- wall_clock_seconds
- peak_context_tokens
- rate_limit_events
- provider_quota_metadata

## 7.1 Budget Profiles

所有 Baseline 與 EOS 必須在同一 Budget Profile 下比較。

```yaml
budget_profile:
  profile_id: medium_v1
  max_total_tokens: 40000
  max_requests: 8
  max_wall_clock_seconds: 180
  max_retries: 2
  max_rounds: 3
  max_population_size: 3
```

建議至少建立：

| Profile | Token | Requests | Wall-clock |
|---|---:|---:|---:|
| Small | 10,000 | 3 | 60s |
| Medium | 40,000 | 8 | 180s |
| Large | 100,000 | 20 | 600s |

MVP Pilot 可先只實作 Medium，但 Schema 必須支援多 Profile。

## 7.2 Fairness Rules

- 不使用「相近預算」等模糊詞。
- 若某方法未用完 Budget，不強迫浪費。
- 超出任一硬上限即該 Run 失敗。
- Retry 必須計入 Request、Token 與時間。
- Offline Holdout Evaluation 成本單獨記錄，不計入 In-loop Budget。
- Strong-model Reference 成本獨立呈現。

---

# 8. Big Pickle and OpenCode Zen Constraints

```yaml
provider: opencode
model_id: big-pickle
full_model_id: opencode/big-pickle
access_path: OpenCode Zen
free_only: true
```

規則：

- 啟動前執行 availability 與 capability probe。
- 不假設 seed、structured output、tool calling、token usage 或 fingerprint 一定可用。
- 不可用欄位記 `unavailable`。
- 不假設 Big Pickle 永久免費。
- 不假設 stealth model 底層身分固定。
- 不將 OpenCode TUI 當作 EOS Runtime Adapter。
- EOS Runtime 使用抽象 OpenAI-compatible Adapter。
- 不得提交 Secrets、公司專有程式碼或私人資料。
- 正式報告必須標示 Provider、Model ID、執行日期與 Availability Snapshot。

---

# 9. Definition of Evolution

## 9.1 Evolution Individual

演化個體固定為：

```text
ExecutionStrategy
```

## 9.2 Genotype

策略的可變配置：

```yaml
strategy_genome:
  genome_id:
  parent_genome_ids:
  role_set:
  prompt_versions:
  context_policy:
  task_decomposition:
  workflow_steps:
  revision_policy:
  generation_parameters:
  model_assignments:
```

## 9.3 Phenotype

策略執行後產生：

- Candidate code
- Public test results
- In-loop private test summary
- Judge results
- Token usage
- Request count
- Latency
- Resource violations

## 9.4 Population

MVP 固定：

```yaml
population_size: 3
elite_count: 1
diversity_survivor_count: 1
mutation_child_count: 1
```

## 9.5 Mutation Allowlist

MVP 允許：

- 修改 Prompt 變數。
- 替換一個 Role Template。
- 增加或刪除一個非核心 Role。
- 修改 Context Visibility。
- 修改 Task Decomposition。
- 修改 Revision Policy。
- 修改合法 Workflow Parameter。
- 修改 Generation Parameter。
- 修改 Model Assignment 欄位。

禁止：

- 修改核心程式碼。
- 修改 Budget。
- 修改 Safety Policy。
- 修改 Sandbox。
- 修改 Test Suite。
- 修改 Trace 規則。
- 讀取 Sealed Holdout。
- 切換付費模型。

---

# 10. Fixed MVP Selection Algorithm

避免 Coding Agent 在實作時自行發明 Selection 規則。

每輪流程：

1. 淘汰違反 Security 或 Policy 的個體。
2. 淘汰違反 Hard Requirement 的個體。
3. 依 In-loop Private Test Pass Count 排序。
4. 保留 deterministic performance 最佳的 Elite 1 名。
5. 從剩餘候選中保留與 Elite 行為差異最大的 Diversity Survivor 1 名。
6. 由 Elite 或 Diversity Survivor 產生 1 個 Mutation Child。
7. 下一輪 Population 維持 3 個。

若所有候選都失敗：

1. 保留失敗數最少的候選 1 名。
2. 生成兩個不同 Mutation Child。
3. 若連續兩輪沒有改善，Early Stop。

## 10.1 Diversity Metric v1

MVP 使用可實作的簡化向量：

```yaml
diversity_features:
  ast_node_histogram:
  algorithmic_pattern_tags:
  code_length_bucket:
  control_flow_shape:
  failure_category_vector:
```

Diversity 只作 Tie-break 與 Survivor Preservation，不取代正確性。


---

# 11. Architecture Modules

## 11.1 CLI

負責：

- 建立 Experiment Draft
- Resolve / Seal Manifest
- 執行 Run
- Resume Run
- 執行 Baseline
- 執行 Offline Holdout
- 查看 Trace
- 匯出報告

## 11.2 Experiment Resolver

負責：

- Capability Probe
- Availability Probe
- Free-only Policy Check
- Sandbox Check
- Task Set Validation
- Budget Validation
- 產生 Resolved Manifest

## 11.3 Evolution Orchestrator

只負責控制流：

- Run / Round Lifecycle
- Budget Guard
- State Transition
- Error Handling
- Retry
- Checkpoint
- Resume
- Stop Conditions

不負責：

- 生成候選
- 執行測試
- 評分
- 套用非法 Mutation

## 11.4 Model Adapter

介面至少包含：

```python
generate(request) -> ModelResponse
probe() -> ModelCapability
healthcheck() -> AvailabilityResult
```

Adapter Modes：

- Fake：單元測試。
- Stub：錯誤路徑測試。
- Replay：回歸測試。
- Live：正式實驗。

正式 Run 預設：

```yaml
adapter_mode: live
allow_response_cache: false
```

## 11.5 Worker Runtime

負責：

- 根據 Genome 建立 Agent Request。
- 套用 Prompt 與 Context Policy。
- 呼叫 Model Adapter。
- 解析 Candidate。
- 標記 Candidate 為 untrusted。
- 記錄 Usage 與 Trace。

不得直接執行 Candidate。

## 11.6 Sandbox Runner

MVP 首選：

- Ubuntu VM
- Rootless Docker 或等價容器
- 無網路
- Read-only base filesystem
- Temp working directory
- CPU / Memory / Process / Time limit
- No Secrets
- Fixed Python version
- Fixed dependency set
- Allowlisted runner command

無可信 Sandbox 時：

- 不執行任意 Python。
- 只允許受限 DSL 或人類預先核准的極小函式格式。
- 不得將 AST Guard 宣稱為 Sandbox。

## 11.7 Deterministic Evaluator

負責：

- Public tests
- In-loop private tests
- Exit status
- Timeout
- Exception category
- Schema validation
- Restricted static analysis
- Resource violation
- Hard Requirement check

## 11.8 In-loop Judge

只處理：

- 可讀性
- 規格理解
- 解法風險
- Pairwise Preference
- Mutation 建議

規則：

- 候選匿名化。
- 候選順序隨機化。
- 不知道 Provider 與 Role。
- 不讀取 Offline Holdout。
- 不輸出單一總分。

## 11.9 Evolution Engine

負責：

- Population
- Selection
- Mutation Proposal
- Parent/Child Lineage
- Next Population

不直接批准 Mutation。

## 11.10 Policy Engine

唯一可批准並套用 Strategy Mutation 的模組。

預設拒絕。

## 11.11 Final Synthesizer

輸出：

```yaml
final_result:
  final_answer:
  selected_candidate_id:
  confidence:
  deterministic_evidence:
  supporting_candidates:
  rejected_candidates:
  unresolved_issues:
  known_risks:
  budget_summary:
  lineage_summary:
```

Final Synthesizer 不可讀取 Sealed Holdout 結果。

## 11.12 Offline Evaluator

使用獨立 Manifest 與權限：

- 執行 Sealed Holdout Tests。
- 計算正式 Quality Metrics。
- 不回傳資料給同一次 Evolution Run。
- 產生 Benchmark Result。

## 11.13 State and Trace Store

SQLite 保存：

- Draft
- Resolved Manifest
- Experiment
- Run
- Round
- AgentRun
- Candidate
- PublicTestResult
- PrivateTestResult
- JudgeResult
- MutationProposal
- PolicyDecision
- EvolutionDecision
- Lineage
- FinalResult
- OfflineResult
- TraceEvent

---

# 12. Security and Authority Boundaries

## 12.1 `test_command` 修正

普通 Task 不接受任意 shell 字串。

改用：

```yaml
test_runner:
  runner_id: python_pytest_pure_function_v1
  suite_ref:
  runtime_profile_id:
```

`runner_id` 必須存在於本地 Registry。

## 12.2 Authority Matrix

| 動作 | Agent | Evolution Engine | Policy Engine | Human |
|---|:---:|:---:|:---:|:---:|
| 提出 Mutation | ✅ | ✅ | – | ✅ |
| 批准 Mutation | ❌ | ❌ | ✅ | ✅ |
| 修改 Budget | ❌ | ❌ | ❌ | ✅ |
| 修改 Sandbox | ❌ | ❌ | ❌ | ✅ |
| 修改 Test Suite | ❌ | ❌ | ❌ | ✅ |
| 讀取 Holdout | ❌ | ❌ | ❌ | Offline Evaluator only |
| 切換付費模型 | ❌ | ❌ | ❌ | ✅ |
| 修改核心程式碼 | ❌ | ❌ | ❌ | Repo workflow only |

## 12.3 Prompt Injection

- Candidate 中的自然語言不具有控制權。
- Policy Engine 只解析結構化 Mutation Schema。
- Candidate 不可觸發 Shell 或工具。
- Judge Output 不可直接變更系統。
- 所有下游資料先經 Schema Validation。

---

# 13. Context and Memory Policy

| 資訊 | Worker | In-loop Judge | Final Synthesizer | Offline Evaluator |
|---|:---:|:---:|:---:|:---:|
| 原始需求 | ✅ | ✅ | ✅ | ✅ |
| Public tests | ✅ | ✅ | ✅ | ✅ |
| 其他候選 | ❌ | 匿名可見 | 存活者可見 | 最終答案 |
| Agent 身分 | 自己 | ❌ | ❌ | ❌ |
| Private test summary | 自己／Parent feedback | ✅ | ✅ | 可記錄 |
| Private test source | ❌ | ❌ | ❌ | ❌ |
| Sealed holdout source | ❌ | ❌ | ❌ | ✅ |
| Sealed holdout result | ❌ | ❌ | ❌ | ✅ |
| Offline result | ❌ | ❌ | ❌ | ✅ |

MVP History 只供離線分析，不自動調整下一個 Experiment。

---

# 14. Data Models

至少實作以下 Pydantic Models：

- ExperimentDraft
- ResolvedExperimentManifest
- BudgetProfile
- Task
- TestSuiteSpec
- TestRunnerSpec
- AgentRole
- AgentProfile
- PromptSpec
- ModelSpec
- ModelCapability
- ContextPolicy
- AgentRun
- Candidate
- PublicTestResult
- PrivateTestResult
- JudgeResult
- ExecutionStrategy
- StrategyGenome
- Population
- MutationProposal
- PolicyDecision
- EvolutionDecision
- LineageRecord
- RoundState
- FinalResult
- OfflineEvaluationResult
- TraceEvent

所有模型必須定義：

- 欄位型別
- 必要性
- 建立者
- 讀取者
- Agent 是否可修改
- 生命週期
- Hash / Version 規則

---

# 15. Required Trace Fields

```yaml
trace:
  experiment_id:
  run_id:
  round_id:
  event_id:
  parent_event_ids:
  provider:
  model_id:
  model_version:
  model_fingerprint:
  availability_snapshot_at:
  prompt_version:
  prompt_hash:
  config_hash:
  context_hash:
  generation_parameters:
  random_seed:
  adapter_mode:
  input_tokens:
  output_tokens:
  request_count:
  retry_count:
  latency:
  monetary_cost:
  quota_metadata:
  candidate_hash:
  policy_decision_ref:
  lineage_ref:
  status:
  error:
  timestamp:
```

Secrets 不得寫入 Trace。

---

# 16. State Machine

```text
CREATE_DRAFT
  ↓
RESOLVE_EXPERIMENT
  ├─ capability unavailable ─→ HARD_STOP
  ├─ provider not free ──────→ HARD_STOP
  ├─ sandbox unavailable ───→ HARD_STOP
  ↓
SEAL_MANIFEST
  ↓
INIT_RUN
  ↓
GENERATE_STRATEGIES
  ↓
EXECUTE_WORKERS
  ↓
RUN_PUBLIC_TESTS
  ↓
RUN_PRIVATE_TESTS
  ↓
DETERMINISTIC_EVALUATE
  ↓
BLIND_JUDGE
  ↓
SELECT
  ↓
PROPOSE_MUTATION
  ↓
POLICY_VALIDATE
  ├─ reject ─→ record and continue
  ↓
BUILD_NEXT_POPULATION
  ├─ continue ─→ EXECUTE_WORKERS
  └─ stop ─────→ FINAL_SYNTHESIS
  ↓
RUN_COMPLETE
  ↓
OFFLINE_HOLDOUT_EVALUATION
  ↓
BENCHMARK_COMPLETE
```

任何 State 發生錯誤：

```text
ERROR
  ↓
classify
  ├─ transient → limited retry
  ├─ candidate failure → mark candidate failed
  ├─ budget exceeded → HARD_STOP
  ├─ provider unavailable → HARD_STOP
  ├─ policy violation → reject operation
  └─ fatal → checkpoint + HARD_STOP
```

---

# 17. Stop Conditions

## 17.1 Hard Stop

- max_rounds
- max_requests
- max_total_tokens
- max_wall_clock_seconds
- max_retries
- Provider unavailable
- Free-only Policy failure
- Sandbox unavailable
- Manifest integrity failure
- Trace persistence failure
- No legal Mutation possible
- Fatal internal error

## 17.2 Early Stop

- 所有 Hard Requirements 通過。
- In-loop private tests 全通過。
- 連續兩輪無改善。
- Population 收斂且無合法 Diversity Mutation。
- 新一輪全部退化。
- Improvement per additional token 低於門檻。
- 全部候選失敗且無不同 Mutation 可產生。

---

# 18. Baselines

所有方法使用相同 Task、Budget Profile、Provider Snapshot 與 Repetition Count。

1. Big Pickle Single-pass
2. Big Pickle Self-refine
3. Big Pickle Best-of-N
4. Fixed Multi-agent Workflow
5. EOS Evolution
6. Optional Strong-model Reference

關鍵比較：

```text
EOS Evolution vs Best-of-N
```

因為兩者都使用多候選與 deterministic tests，差別在 Strategy Evolution。

---

# 19. Benchmark Plan

## 19.1 Pilot

- 20 個任務。
- 每種方法執行 3 次。
- Medium Budget Profile。
- Public / Private / Holdout 測試分離。
- 使用相同 Provider Snapshot。
- 所有失敗與超限都列入結果，不可排除。

## 19.2 Formal Benchmark

- 至少 50 個任務。
- 至少 3 種題型：
  - list / sequence transformation
  - parsing / validation
  - graph / interval / scheduling logic
- 每方法至少 3 次。
- 使用 Sealed Holdout。
- 計算信賴區間。
- 題型分層報告。

## 19.3 Success Criteria

EOS 必須同時滿足：

- 相較 Single-pass，Holdout pass rate 提升至少 10 percentage points。
- 相較最佳 equal-budget baseline，提升至少 5 percentage points。
- 不超過相同 Budget Profile。
- Regression rate 低於 10%。
- 至少 3 次重複方向一致。
- 改善不是少數單一題型造成。
- 信賴區間不足時，只能標示「尚無法確認」。

---

# 20. Project Directory

```text
eos/
├── README.md
├── pyproject.toml
├── config/
│   ├── experiment_draft.example.yaml
│   ├── budget_profiles.yaml
│   └── runner_registry.yaml
├── eos/
│   ├── core/
│   │   ├── orchestrator.py
│   │   ├── state_machine.py
│   │   ├── budget_guard.py
│   │   └── errors.py
│   ├── schemas/
│   ├── providers/
│   │   ├── base.py
│   │   ├── opencode.py
│   │   ├── fake.py
│   │   ├── stub.py
│   │   ├── replay.py
│   │   └── probe.py
│   ├── agents/
│   ├── evaluators/
│   │   ├── deterministic.py
│   │   ├── judge.py
│   │   └── offline.py
│   ├── sandbox/
│   │   ├── runner.py
│   │   ├── registry.py
│   │   └── backends/
│   ├── evolution/
│   │   ├── population.py
│   │   ├── selection.py
│   │   ├── mutation.py
│   │   └── diversity.py
│   ├── policies/
│   ├── context/
│   ├── storage/
│   ├── reporting/
│   └── cli/
├── tests/
├── benchmarks/
│   ├── tasks/
│   ├── public_tests/
│   ├── private_tests/
│   ├── sealed_holdout/
│   └── baselines/
├── examples/
└── docs/
    ├── EOS_MVP_ENGINEERING_PLAN.md
    ├── requirements.md
    ├── decisions.md
    └── runbook.md
```


---

# 21. Development Phases

## Phase 0：Repository Inventory、Requirements、Draft Schema

輸出：

- Repository inventory
- Requirements IDs
- ExperimentDraft schema
- BudgetProfile schema
- Runner Registry schema
- Decision Log

驗收：

- 不再假設 Greenfield，必須以實際 Repository 檢查為準。
- Requirements 使用穩定 ID，不使用易失效章節引用。

## Phase 1：Resolver、Manifest、Model Adapter

輸出：

- Capability Probe
- Availability Probe
- Free-only Check
- Resolved Manifest
- Fake / Stub / Replay / Live Adapter
- OpenCode Zen Adapter

驗收：

- Draft → Resolve → Seal 流程可測。
- Sealed Manifest 不可修改。
- 正式 Live Mode 不使用 Response Cache。

## Phase 2：Sandbox、Test Runner、Trace

輸出：

- Runner Registry
- Linux / Docker Sandbox backend
- Public / Private Test Runner
- SQLite Trace Store

驗收：

- 不接受任意 shell test command。
- Candidate 無法連網。
- 無 Sandbox 時 Hard Stop。
- Trace 無 Secrets。

## Phase 3：Single-round Candidate Pipeline

輸出：

- Strategy Generator
- Worker Runtime
- Deterministic Evaluator
- Blind Judge

驗收：

- 可完成三候選單輪 Demo。
- Candidate Context 隔離。
- Judge 匿名化。
- Private Test 只回有限摘要。

## Phase 4：Evolution Core

輸出：

- Population
- Fixed Selection Algorithm
- Diversity Metric v1
- Mutation Proposal
- Policy Engine
- Lineage

驗收：

- 非法 Mutation 全部拒絕。
- 合法 Mutation 留完整 Parent/Child 證據。

## Phase 5：Multi-round Orchestrator

輸出：

- State Machine
- Budget Guard
- Stop Conditions
- Checkpoint
- Resume

驗收：

- 多輪 Loop 可跑。
- Kill 後可 Resume。
- 不可超出 Budget。

## Phase 6：Final Synthesizer 與完整 Vertical Slice

輸出：

- Final Synthesizer
- End-to-end Vertical Slice
- Final Result
- 完整 Trace 與 Lineage

驗收：

- Phase 6 結束才算 Vertical Slice 完成。
- Final Synthesizer 不讀 Holdout。
- Failed Candidate 不得被重新引入。

## Phase 7：Baselines 與 Offline Evaluator

輸出：

- Single-pass
- Self-refine
- Best-of-N
- Fixed Workflow
- Offline Holdout Evaluator
- Budget Parity Validator

驗收：

- Holdout 結果不回流。
- 每個方法都符合相同 Budget Profile。

## Phase 8：Pilot Benchmark

輸出：

- 20 Tasks × 5 Methods × 3 Repeats
- Pilot Report
- Judge-vs-Holdout Agreement Report
- Resource Frontier Report

驗收：

- 不排除失敗 Run。
- 結論附信賴區間與限制。

## Phase 9：正式 Benchmark 與異質模型擴充

輸出：

- 50+ Task Formal Benchmark
- Optional heterogeneous free-model pool
- Final MVP Report

此階段前不得宣稱 EOS 假設成立。

---

# 22. First 12 Implementation Task Cards

## EOS-001 Repository Inventory

```yaml
task_id: EOS-001
title: Repository inventory and gap analysis
objective: 檢查目前 repository 真實狀態，建立 inventory 與 gap analysis
dependencies: []
inputs:
  - current repository
implementation_steps:
  - 列出所有檔案與目錄
  - 檢查 git status 與 git history
  - 確認現有程式碼、設定、測試與文件
  - 對照本 Plan 建立 gap analysis
files_to_create_or_modify:
  - docs/repository_inventory.md
  - docs/gap_analysis.md
tests:
  - verify listed paths exist
acceptance_criteria:
  - 不再以未驗證的 Greenfield 假設規劃
risks:
  - repository 內容與 Plan 不一致
output_target:
  primary:
    - docs/repository_inventory.md
    - docs/gap_analysis.md
  verification:
    - repository path inventory
```

## EOS-002 Requirements and Decision IDs

```yaml
task_id: EOS-002
title: Stable requirement and decision identifiers
objective: 將本 Plan 的硬規則轉成穩定 Requirement IDs
dependencies:
  - EOS-001
inputs:
  - EOS MVP Engineering Plan v2
implementation_steps:
  - 建立 REQ-EVO、REQ-EVAL、REQ-SEC、REQ-BUDGET、REQ-DATA 類別
  - 建立 Decision Log
files_to_create_or_modify:
  - docs/requirements.md
  - docs/decisions.md
tests:
  - all hard requirements have unique IDs
acceptance_criteria:
  - 後續程式碼與測試可引用 Requirement ID
risks:
  - 規則遺漏
output_target:
  primary:
    - docs/requirements.md
    - docs/decisions.md
```

## EOS-003 Core Schemas

```yaml
task_id: EOS-003
title: Core Pydantic schemas
objective: 建立 Draft、Manifest、Budget、Task、Strategy、Trace 等核心資料模型
dependencies:
  - EOS-002
inputs:
  - Section 14 Data Models
implementation_steps:
  - 實作 Pydantic models
  - 定義 immutable 與 agent-mutable 欄位
  - 實作 hash/version helpers
files_to_create_or_modify:
  - eos/schemas/
tests:
  - schema validation
  - immutability
  - hash stability
acceptance_criteria:
  - 所有核心模型可序列化與驗證
risks:
  - 欄位過度設計
output_target:
  primary:
    - eos/schemas/
  verification:
    - tests/schemas/
```

## EOS-004 Budget Profiles and Runner Registry

```yaml
task_id: EOS-004
title: Budget profiles and trusted runner registry
objective: 建立固定 Budget Profile 與 Test Runner Registry
dependencies:
  - EOS-003
inputs:
  - Sections 7 and 12
implementation_steps:
  - 建立 Small/Medium/Large Budget Profile
  - 建立 python_pytest_pure_function_v1 runner
  - 禁止任意 shell command
files_to_create_or_modify:
  - config/budget_profiles.yaml
  - config/runner_registry.yaml
  - eos/sandbox/registry.py
tests:
  - unknown runner rejected
  - budget validation
acceptance_criteria:
  - Task 只能引用受信任 runner_id
risks:
  - runner registry 權限過寬
output_target:
  primary:
    - config/budget_profiles.yaml
    - config/runner_registry.yaml
    - eos/sandbox/registry.py
  verification:
    - tests/sandbox/test_registry.py
```

## EOS-005 Model Adapter Family

```yaml
task_id: EOS-005
title: Model adapter interfaces and test adapters
objective: 建立 Fake、Stub、Replay、Live Adapter 契約
dependencies:
  - EOS-003
inputs:
  - Section 11.4
implementation_steps:
  - 定義 base adapter
  - 實作 fake/stub/replay
  - 正式 run 預設 allow_response_cache=false
files_to_create_or_modify:
  - eos/providers/base.py
  - eos/providers/fake.py
  - eos/providers/stub.py
  - eos/providers/replay.py
tests:
  - adapter contract
  - replay determinism
  - live mode no implicit cache
acceptance_criteria:
  - 核心測試不依賴真實 API
risks:
  - Replay 被誤用於正式實驗
output_target:
  primary:
    - eos/providers/
  verification:
    - tests/providers/
```

## EOS-006 OpenCode Zen Adapter and Resolver

```yaml
task_id: EOS-006
title: OpenCode Zen adapter, probes and manifest resolver
objective: 支援 Big Pickle Availability/Capability Probe 與 Draft→Resolved Manifest
dependencies:
  - EOS-005
inputs:
  - ExperimentDraft
  - OpenCode Zen credentials from environment
implementation_steps:
  - 實作 OpenAI-compatible request
  - 實作 availability/capability probe
  - 實作 free-only policy check
  - 產生 sealed manifest
files_to_create_or_modify:
  - eos/providers/opencode.py
  - eos/providers/probe.py
  - eos/core/resolver.py
tests:
  - stubbed probe
  - provider unavailable
  - non-free hard stop
  - sealed manifest immutable
acceptance_criteria:
  - Big Pickle metadata 缺失時記 unavailable
  - 不靜默切換模型
risks:
  - Provider schema 變動
output_target:
  primary:
    - eos/providers/opencode.py
    - eos/providers/probe.py
    - eos/core/resolver.py
  verification:
    - tests/providers/test_opencode.py
    - tests/core/test_resolver.py
```

## EOS-007 SQLite Trace Store

```yaml
task_id: EOS-007
title: SQLite state and append-only trace store
objective: 保存 Run、Round、Candidate、Decision、Lineage 與 Trace
dependencies:
  - EOS-003
inputs:
  - Trace fields
implementation_steps:
  - 建立 schema 與 migrations
  - 實作 append-only event writer
  - 實作 secret redaction
  - 實作 checkpoint query
files_to_create_or_modify:
  - eos/storage/
tests:
  - trace completeness
  - append-only
  - secret redaction
  - checkpoint retrieval
acceptance_criteria:
  - 所有必要欄位可保存
  - Trace 無明文 Secrets
risks:
  - schema migration complexity
output_target:
  primary:
    - eos/storage/
  verification:
    - tests/storage/
```

## EOS-008 Sandbox Runner

```yaml
task_id: EOS-008
title: Trusted Linux or Docker sandbox runner
objective: 在無網路、有限資源環境執行候選程式
dependencies:
  - EOS-004
  - EOS-007
inputs:
  - trusted runner registry
implementation_steps:
  - 實作 container backend
  - 設定 no-network、CPU、memory、time、process limits
  - 使用 temp directory
  - 保存 stdout/stderr/exit code
files_to_create_or_modify:
  - eos/sandbox/runner.py
  - eos/sandbox/backends/
tests:
  - network blocked
  - timeout
  - memory limit
  - filesystem isolation
  - command allowlist
acceptance_criteria:
  - 無可信 backend 時 Hard Stop
  - 不使用 AST guard 冒充 sandbox
risks:
  - host-specific container behavior
output_target:
  primary:
    - eos/sandbox/
  verification:
    - tests/sandbox/
```


## EOS-009 Worker and Deterministic Evaluator

```yaml
task_id: EOS-009
title: Sequential worker and deterministic evaluator
objective: Strategy→Candidate→Public/Private Test Result
dependencies:
  - EOS-005
  - EOS-007
  - EOS-008
inputs:
  - StrategyGenome
  - Task
implementation_steps:
  - 建立 Worker Runtime
  - 套用 Context Policy
  - 產生 untrusted Candidate
  - 執行 Public Tests
  - 執行 Private Tests
  - 只回傳有限 Private feedback
files_to_create_or_modify:
  - eos/agents/worker.py
  - eos/evaluators/deterministic.py
tests:
  - context isolation
  - untrusted candidate handling
  - private test source not exposed
acceptance_criteria:
  - 可完成三候選單輪 deterministic evaluation
risks:
  - Private feedback 洩漏測試細節
output_target:
  primary:
    - eos/agents/worker.py
    - eos/evaluators/deterministic.py
  verification:
    - tests/agents/
    - tests/evaluators/
```

## EOS-010 Blind Judge

```yaml
task_id: EOS-010
title: Anonymous multi-dimensional in-loop judge
objective: 對匿名候選提供 Pairwise Preference 與 Mutation 建議
dependencies:
  - EOS-009
inputs:
  - anonymized candidates
  - deterministic summaries
implementation_steps:
  - 匿名化候選
  - 隨機排列
  - Structured JudgeResult
  - 禁止單一總分
files_to_create_or_modify:
  - eos/evaluators/judge.py
tests:
  - anonymization
  - order randomization
  - no provider identity
  - no single aggregate score
acceptance_criteria:
  - Judge 不可讀 Holdout 或 Agent 身分
risks:
  - 同模型偏見
output_target:
  primary:
    - eos/evaluators/judge.py
  verification:
    - tests/evaluators/test_judge.py
```

## EOS-011 Evolution and Policy Core

```yaml
task_id: EOS-011
title: Fixed selection, mutation and policy engine
objective: 實作固定 MVP Selection Algorithm 與 Policy-gated Mutation
dependencies:
  - EOS-009
  - EOS-010
inputs:
  - Population
  - TestResult
  - JudgeResult
implementation_steps:
  - 實作 Hard Gate
  - 實作 Elite selection
  - 實作 Diversity survivor
  - 實作 Mutation child
  - 實作 allowlist validation
  - 保存 lineage
files_to_create_or_modify:
  - eos/evolution/
  - eos/policies/
tests:
  - fixed selection algorithm
  - illegal mutation rejection
  - lineage integrity
  - all-failed fallback
acceptance_criteria:
  - Population 維持 3 個
  - Mutation 不可修改受保護欄位
risks:
  - Diversity metric 過度簡化
output_target:
  primary:
    - eos/evolution/
    - eos/policies/
  verification:
    - tests/evolution/
    - tests/policies/
```

## EOS-012 Orchestrator and Vertical Slice

```yaml
task_id: EOS-012
title: Multi-round orchestrator and complete vertical slice
objective: 串接 Resolver、Worker、Evaluator、Evolution、Synthesizer 與 Trace
dependencies:
  - EOS-006
  - EOS-007
  - EOS-008
  - EOS-009
  - EOS-010
  - EOS-011
inputs:
  - sealed manifest
  - sample task
implementation_steps:
  - 實作 state machine
  - 實作 budget guard
  - 實作 checkpoints/resume
  - 實作 final synthesizer
  - 完成 E2E replay test
files_to_create_or_modify:
  - eos/core/orchestrator.py
  - eos/core/state_machine.py
  - eos/core/budget_guard.py
  - eos/orchestration/synthesizer.py
  - eos/cli/
tests:
  - e2e replay
  - budget hard stop
  - resume
  - no holdout access
  - failed candidate not reintroduced
acceptance_criteria:
  - 完整 Vertical Slice 可在 Replay Mode 確定性通過
  - Live Mode 可 opt-in 執行 Big Pickle
risks:
  - 模組整合錯誤
output_target:
  primary:
    - eos/core/
    - eos/orchestration/
    - eos/cli/
  verification:
    - tests/e2e/test_vertical_slice.py
```

---

# 23. Claude Implementation Instructions

交由 Claude 繼續實作時，必須遵守：

1. 先執行 EOS-001，不得假設 Repository 為空。
2. 一次只執行一張 Task Card。
3. 每張 Task Card 完成後：
   - 執行相關測試。
   - 顯示測試結果。
   - 列出新增／修改檔案。
   - 更新 `docs/decisions.md`。
   - 更新 `docs/gap_analysis.md`。
4. 不可跳到 Web UI、並行系統或 Meta-evolution。
5. 不可自行放寬 Sandbox、安全或 Budget 規則。
6. 不可把任意 shell 字串當作 Test Runner。
7. 不可讓 In-loop Runtime 讀取 Sealed Holdout。
8. 不可使用 Replay Adapter 產生正式 Benchmark 結論。
9. 若 Big Pickle 不可用，不得改用付費模型。
10. 若遇到未決定細節，優先採：
    - 最小
    - 可測試
    - 可回滾
    - 預設拒絕
    - 不增加新依賴
11. 所有 Task Card 都必須保留 `output_target`。
12. 完成 EOS-012 前，不得宣稱 EOS MVP 已完成。
13. 完成正式 Benchmark 前，不得宣稱 EOS 假設成立。

---

# 24. Definition of Done

EOS MVP 只有在以下條件全部完成時才算完成：

- Draft → Resolve → Seal Manifest 流程完成。
- Big Pickle Adapter 與 Capability Probe 可用。
- Free-only Policy 生效。
- 三層 Test Isolation 生效。
- Sealed Holdout 不可被 Runtime 存取。
- Sandbox 安全測試通過。
- 三候選 Population 可執行。
- 固定 Selection Algorithm 可執行。
- Mutation 受 Policy Engine 限制。
- Parent/Child Lineage 完整。
- Budget Guard 與 Stop Conditions 生效。
- Checkpoint / Resume 生效。
- Complete Vertical Slice 通過。
- Single-pass、Self-refine、Best-of-N、Fixed Workflow 與 EOS Baseline 可執行。
- Offline Holdout Evaluator 完成。
- Pilot 20 Tasks × 3 Repeats 完成。
- 所有失敗 Run 都包含於報告。
- 結果附 Provider Snapshot、信賴區間與限制。
- 未達門檻時明確回報「尚無法確認」。

---

# 25. Unresolved Research Questions

- Big Pickle 的版本與 fingerprint 可取得程度。
- Big Pickle 是否支援穩定 Structured Output。
- In-loop Judge 對 deterministic outcome 的額外價值。
- Diversity Metric v1 是否能預測不同失敗模式。
- Private Test feedback 應提供多少資訊才不會導致測試過擬合。
- Strategy Mutation 是否在 equal-budget 下優於 Best-of-N。
- Task-level Evolution 的成果是否值得擴充到 Meta-evolution。
- 異質免費模型是否降低相關性錯誤。
- 免費模型漂移對長期 Benchmark 的影響。

---

# 26. Final Implementation Boundary

本 Plan 核心優先順序：

```text
可信測試
→ 公平比較
→ 可追蹤演化
→ 安全執行
→ 可重現實驗
→ 才是增加 Agent 數量
```

任何實作若犧牲前五項，只為了讓更多 Agent 同時說話，均不符合 EOS MVP。

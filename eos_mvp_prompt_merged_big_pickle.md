你是一位資深 AI 系統架構師、Agent Orchestration 工程師、實驗系統設計者與軟體技術主管。

你的任務是為 **Evolution Operating System（EOS）** 制定一份可以實際執行、測試、驗證與逐步擴展的 MVP 工程計畫。

本次任務只制定工程計畫，不直接實作完整系統。可以提供必要的 Schema、介面草稿、State Machine、Sequence Diagram 與 pseudocode，但不得生成完整程式碼。

# 1. 專案背景與核心研究假設

EOS 的核心研究假設是：

> 多個較弱、低成本或免費的語言模型，透過受控的分工、競爭、批判、程式驗證、選擇、變異與多輪迭代，可能在合理的資源消耗下，產出接近或超越單次頂尖模型的結果。

這是一個必須透過實驗驗證的假設，不得預設其必然成立。

EOS 不應只是：

- Multi-Agent Chat
- 固定角色工作流
- 多個模型依序重寫答案
- Writer / Reviewer Loop
- Best-of-N Sampling 換一個名稱
- 單純依靠增加 Agent 數量提升品質
- 使用單一總分挑選答案

EOS 必須能回答：

- 哪些策略造成品質改善？
- 哪些變異造成品質退化？
- 哪些角色、Prompt、上下文或工作流實際有貢獻？
- 改善是否能跨題目與重複執行穩定出現？
- 改善是否值得額外的 Token、請求數、延遲與系統複雜度？
- EOS 是否優於相同計算預算下的簡單方法？

# 2. 成本效率的定義

EOS 的核心不是單純追求最高品質，而是追求可驗證的資源效率。

由於 MVP 優先使用免費模型，不能只用「美元成本」計算品質／成本。當貨幣成本為零時，品質除以美元會失去意義。

MVP 必須同時記錄並比較：

- Monetary cost
- Input tokens
- Output tokens
- Total tokens
- Request count
- Wall-clock latency
- Retry count
- Rate-limit / quota consumption
- Peak context size
- Quality per 1M tokens
- Quality per request
- Improvement per additional token
- Improvement per additional second

任何「EOS 更有效率」的結論，都不得只因目前 API 價格為零而成立。

# 3. 當前 MVP 決策預設

規劃時使用以下預設，不要把已決定事項重新丟回使用者選擇：

## 3.1 MVP 任務類型

MVP 固定選擇：

> **程式碼類任務**

理由：

- 可以使用 unit tests、執行結果、schema validation 與 static analysis 驗證。
- 能降低弱模型裁判的主觀偏誤。
- 適合使用 OpenCode 與 Big Pickle 進行初期測試。
- 能清楚區分「答案看起來合理」與「程式實際正確」。

開放式散文、主觀創作與純策略報告不納入第一階段 Benchmark。

首批程式任務應避免：

- 需要網路即時資料
- 需要大型外部服務
- 需要 GPU
- 需要不可信套件安裝
- 需要祕密金鑰
- 無法在隔離環境中自動驗證

## 3.2 主要模型與 Provider

MVP 第一階段的主要模型設定為：

```yaml
provider: opencode
model_id: big-pickle
full_model_id: opencode/big-pickle
access_path: OpenCode Zen
pricing_assumption: currently_free_but_not_guaranteed
```

規劃必須區分：

1. **Development Harness**
   可以使用 OpenCode CLI 與 Big Pickle 協助規劃、撰寫與檢查 EOS 程式碼。

2. **EOS Runtime Model Provider**
   EOS 執行時，優先透過抽象化的 OpenAI-compatible Model Adapter 呼叫 OpenCode Zen API。
   不要把 OpenCode TUI 或互動式 CLI 當成 EOS 核心模型介面，除非能提出必要理由。

Big Pickle 是 stealth model，因此：

- 不得假設其底層模型身分固定。
- 不得把推測出的底層模型名稱當成實驗事實。
- 必須記錄 provider、model ID、執行日期、API 回傳的可用版本資訊與模型 fingerprint。
- Provider 未提供版本、seed 或 fingerprint 時，必須記錄為 `unavailable`，不得假造。
- 所有 Benchmark 結論必須標示為 provider-specific 與 time-bounded。
- 啟動實驗前必須執行 capability probe 與 availability check。
- 若 Big Pickle 不再免費或不可用，不得靜默切換到付費模型。

免費期間的資料可能被用於改善模型，因此：

- 不得提交機密程式碼、私人資料、API Key、Secrets 或公司專有內容。
- Benchmark 使用公開、合成或專門建立的無敏感資料題目。

## 3.3 模型多樣性策略

第一階段允許所有 Worker、Critic 與 In-loop Judge 都使用 Big Pickle，以驗證：

> 同一模型透過角色、Prompt、上下文隔離與演化流程，是否能產生可測量改善。

但必須明確承認：

- 多個 Big Pickle 實例不等於真正的模型多樣性。
- 相同模型可能產生高度相關的錯誤。
- 第一階段不能據此證明異質模型群體的效果。

後續階段可以加入其他當時仍可用的免費模型，建立 heterogeneous free-model pool，但模型清單必須在實驗開始時動態探測並凍結到 Experiment Manifest，不得假設免費模型永久存在。

# 4. 長期願景與 MVP 邊界

## 4.1 長期願景

長期而言，以下元素都可以成為被評估與演化的對象：

- Agent 角色
- Agent Prompt
- 模型選擇
- 任務拆解方式
- 工作流程
- 上下文配置
- 工具權限
- 評分器
- 組織結構
- 領導策略
- Manager / Judge / Coordinator
- 終止策略

CEO、Manager、Judge 等名稱代表可替換的決策或協調策略，不要求系統模仿真實企業階級。

## 4.2 MVP 實際演化範圍

MVP 優先允許以下項目在受控範圍內演化：

- 角色配置
- Agent Prompt
- 候選解法
- 任務拆解策略
- 上下文選擇
- 執行順序
- 合法的工作流參數
- 模型指派欄位，即使第一階段只有一個實際模型

以下項目在 MVP 只設計成可替換介面，不實作自主演化：

- Manager 實作
- Judge 實作
- 組織結構
- 核心終止策略
- 核心安全規則
- EOS 核心程式碼

LLM 可以提出修改建議，但不得直接修改 EOS 核心程式碼、安全政策、預算硬上限或工具權限上限。

# 5. 核心原則

1. 能用程式、測試或明確規則驗證的結果，不交給 LLM 主觀判斷。
2. 無法完全程式化判斷的項目，才使用盲評、成對比較、多裁判與交叉評估。
3. In-loop Judge 與 Offline Evaluator 必須分離。
4. Offline Evaluator 不得將答案或評分回饋送回演化 loop。
5. 不使用單一 Reward 分數決定所有結果。
6. 不得把多維度評估壓縮成沒有解釋的加權總分。
7. 優先使用 Hard Gates、Constraint Satisfaction、Pairwise Preference 與 Pareto Dominance。
8. 避免多數決造成群體幻覺或錯誤共識。
9. Agent 不可自行宣稱任務完成。
10. 角色名稱不同不代表行為真正不同，必須驗證實際貢獻與輸出差異。
11. 每次選擇、淘汰與變異都必須保存理由、證據與 lineage。
12. 系統必須有不可由 Agent 修改的成本、輪數、請求數、時間與 Agent 數量硬上限。
13. LLM 只能提出 Mutation Proposal，由確定性的 Policy Engine 驗證並套用合法變更。
14. 候選答案、程式碼與 Agent 輸出一律視為不可信輸入。
15. 未經 Policy Engine 批准，Agent 輸出不得直接觸發 shell、檔案修改或其他工具。
16. 模型身分、角色身分與候選順序應在適當情況下對 Judge 隱藏。
17. 所有結論必須區分已驗證事實、推論、假設與未解問題。
18. 不得把「多花資源得到更好結果」直接宣稱為演化機制有效。

# 6. 最小演化模型

為避免 EOS 退化成普通修稿流程，請明確定義：

## 6.1 Evolution Individual

說明可被選擇與淘汰的個體是什麼。

MVP 建議以 `ExecutionStrategy` 作為演化個體，包括：

- Role set
- Prompt versions
- Context policy
- Task decomposition
- Workflow steps
- Revision policy
- Generation parameters
- Model assignment

## 6.2 Genotype 與 Phenotype

必須區分：

- **Genotype**：Execution Strategy 的可變配置。
- **Phenotype**：該策略實際執行後產生的候選程式碼、測試結果、成本與 trace。

不得只演化答案文字，卻宣稱整個工作流已演化。

## 6.3 Strategy Genome

至少包含：

```yaml
genome_id:
parent_genome_ids:
role_set:
prompt_versions:
model_assignments:
context_policy:
task_decomposition:
workflow_steps:
revision_policy:
generation_parameters:
```

## 6.4 Population

說明每一輪哪些 Strategy Genome 構成 Population，以及 Population 大小如何受到預算限制。

## 6.5 Mutation

允許的變異可以包括：

- 修改 Prompt 變數
- 替換角色
- 增加或刪除一個角色
- 修改上下文可見範圍
- 修改任務拆解方式
- 修改合法工作流參數
- 修改 generation parameters
- 修改模型指派欄位

## 6.6 Selection

Selection 應依序考慮：

1. Hard requirements
2. Deterministic test results
3. Security / policy violations
4. Constraint compliance
5. Pairwise preference
6. Pareto dominance
7. Token、請求與延遲成本
8. Diversity preservation

不得只依賴單一加權總分。

## 6.7 Lineage

每個新個體必須記錄：

- Parent genome
- Mutation Proposal
- Mutation 原因
- 實際套用的變更
- 測試與評估結果
- 是否存活至下一輪

請明確說明普通答案修訂與真正策略演化的差異。

# 7. MVP 核心模組

## 7.1 Evolution Orchestrator

負責控制流，不直接生成答案或評分：

- 建立 Experiment 與 Run
- 初始化 Round
- 呼叫各模組
- 管理 State Transition
- 執行硬性預算檢查
- 處理錯誤與有限重試
- 執行停止條件
- 保存中間狀態
- 支援安全恢復
- 決定是否進入 Final Synthesis

## 7.2 Task Manager

至少包含：

```yaml
task_id:
task_type:
goal:
input:
constraints:
deliverables:
output_target:
evaluation_criteria:
hard_requirements:
test_command:
ground_truth_ref:
allowed_tools:
forbidden_actions:
max_rounds:
max_agents:
max_requests:
token_budget:
time_budget:
baseline_configuration:
```

Task Manager 不直接解題。

## 7.3 Role / Initial Strategy Generator

每個角色至少包含：

```yaml
role_id:
name:
objective:
responsibilities:
input_scope:
context_visibility:
allowed_tools:
forbidden_actions:
expected_output:
success_criteria:
```

角色不可只依賴固定清單，但 MVP 可以提供 fallback templates。

## 7.4 Model Adapter 與 Capability Probe

Model Adapter 必須：

- 抽象化 Provider 與 model ID
- 第一版支援 OpenAI-compatible API
- 支援 OpenCode Zen
- 記錄實際 request parameters 與 response metadata
- 支援 timeout、有限重試與錯誤分類
- 支援 structured output 能力探測
- 支援 tool calling 能力探測
- 支援 seed、temperature 與 token usage 能力探測
- 對缺少的 metadata 記錄 `unavailable`
- 不得在 Provider 不可用時靜默切換到付費模型

不應把 Provider 名稱、免費狀態或模型能力硬編碼為永久事實。

## 7.5 Worker Runtime

負責：

- 建立 Agent 執行實例
- 指派角色、模型、Prompt、上下文與工具
- 執行 Agent
- 記錄輸入、輸出、Token、請求、延遲與錯誤
- 執行 timeout
- 隔離 Agent 上下文
- 將 Agent 產生的程式碼視為不可信資料
- 將程式碼送往受控測試執行器，而不是直接任意執行

MVP 使用同步或序列執行。

介面不得阻礙未來加入併發，但第一版不實作分散式排程、訊息佇列或多機系統。

## 7.6 Sandbox Test Runner

因 MVP 是程式碼任務，必須設計受控測試執行器：

- 使用固定語言與固定工具鏈
- 設定 CPU、記憶體與時間限制
- 禁止網路存取
- 使用暫存工作目錄
- 使用 allowlist 指令
- 不掛載 Secrets
- 保存 stdout、stderr、exit code 與 test report
- 測試完成後清理環境
- 將測試結果視為 Deterministic Evaluation 的主要依據

若 MVP 第一版無法安全執行任意程式碼，必須縮小任務範圍，不能用不受控 shell 取代 Sandbox。

## 7.7 Context and Memory Policy

必須定義：

- Agent 可以看到哪些原始需求
- 是否能看到其他候選答案
- 是否能看到其他 Agent 身分
- 是否能看到 Judge 回饋
- 哪些資料可跨 Round 保留
- 哪些資料必須隔離
- 哪些內容可提供給 Final Synthesizer
- 如何防止錯誤內容污染後續 Agent

MVP 可以包含：

- Run-scoped memory
- Round state
- Experiment history
- Prompt registry
- Candidate lineage

MVP 不實作不受限制的永久個人記憶。

## 7.8 Evaluator System

Evaluator 分成三層：

### A. Deterministic Evaluators

例如：

- Unit tests
- Exit code
- Schema validation
- Static analysis
- Formatting / lint rules
- Constraint compliance
- Resource-limit violation

### B. In-loop Judges

- 使用 Big Pickle 或其他當期允許的免費模型。
- 只協助選擇、批判、提出 Mutation。
- 不得接觸 Offline Benchmark 結果。
- 應進行候選匿名化與順序隨機化。
- 不得只輸出一個總分。

Judge Result 至少包含：

```yaml
judge_result_id:
judge_id:
candidate_id:
evaluation_method:
dimension_results:
hard_failures:
pairwise_preference:
confidence:
evidence:
evidence_provenance:
failure_reasons:
recommended_action:
```

### C. Offline Evaluators

- 完全位於演化 loop 外。
- 優先使用 ground truth、hidden tests 與 deterministic metrics。
- 可選擇加入人工盲評或強模型參考評估。
- Offline 結果不得回流至當次 Run。
- 若使用強模型，必須凍結模型、Prompt 與參數，並單獨記錄成本。

## 7.9 Evolution Engine 與 Policy Engine

Evolution Engine 負責：

- 維護 Population
- 保存 Strategy Genome
- 產生或接收 Mutation Proposal
- 保留或淘汰候選
- 產生下一輪個體
- 保存 Parent / Child lineage
- 判斷是否重新拆題
- 判斷是否修改角色、Prompt、上下文或工作流
- 判斷是否進入下一輪
- 判斷是否提前停止

Mutation Proposal 至少包含：

```yaml
mutation_proposal_id:
target_genome_id:
proposed_changes:
reason:
supporting_evidence:
expected_benefit:
risk:
```

Policy Engine 只能批准 allowlist 內的修改。

不得由 Agent 修改：

- 核心程式碼
- 安全規則
- Secrets
- 預算硬上限
- 系統權限
- Sandbox 規則
- Trace 與 Audit 規則
- Provider 自動付費設定

## 7.10 State, Trace and Experiment Store

使用 SQLite 或等價本地儲存保存：

- Experiment Manifest
- Run
- Round
- Task
- Agent Profile
- Prompt Version
- Model Configuration
- Capability Probe
- Candidate
- Test Result
- Judge Result
- Mutation Proposal
- Evolution Decision
- Lineage
- Final Result
- Error / Retry Record

每次執行至少記錄：

```yaml
experiment_id:
run_id:
round_id:
agent_run_id:
parent_ids:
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
input_tokens:
output_tokens:
request_count:
latency:
retry_count:
monetary_cost:
quota_metadata:
status:
error:
timestamp:
```

Trace 不得保存明文 API Key、Token、Secrets 或未處理的敏感資訊。

## 7.11 Final Synthesizer

負責：

- 閱讀存活候選
- 閱讀多維度 Judge 結果
- 閱讀 deterministic test evidence
- 解決候選衝突
- 移除重複與失敗內容
- 拒絕已被 Hard Gate 淘汰的主張
- 產出單一最終答案

輸出至少包含：

```yaml
final_answer:
confidence:
supporting_candidates:
supporting_evidence:
rejected_claims:
unresolved_issues:
known_risks:
budget_summary:
lineage_summary:
```

Final Synthesizer 不得重新引入未通過必要測試的程式碼，除非重新執行並取得新的合格證據。

# 8. MVP 執行流程

```text
User Coding Task
  ↓
Task Manager
  ↓
Evolution Orchestrator
  ↓
Capability / Availability Probe
  ↓
Role Generator / Initial Strategy Generator
  ↓
Worker Runtime
  ↓
Candidate Population
  ↓
Sandbox Test Runner
  ↓
Deterministic Evaluators
  ↓
Blind In-loop Judges
  ↓
Evolution Engine
  ↓
Policy-approved Selection + Mutation
  ↓
Next Round Population
  ↓
Stop Condition
  ↓
Final Synthesizer
  ↓
Final Result + Trace + Lineage
  ↓
Offline Evaluator（Benchmark only, loop 外）
```

請分別描述：

- Control Flow
- Data Flow
- State Transition
- Error Flow
- Audit Flow

# 9. Benchmark 與公平比較

EOS 必須至少與以下方法比較：

1. **Big Pickle Single-pass**
   單次回答。

2. **Big Pickle Self-refine**
   使用相近請求數或 Token 預算，由同一模型自行批判與修正。

3. **Big Pickle Best-of-N**
   使用相同候選數與相近 Token 預算，直接產生多個答案並以 deterministic tests 選擇。

4. **Fixed Multi-agent Workflow**
   使用固定角色與固定流程，不進行 Strategy Mutation。

5. **EOS Evolution**
   使用 Population、Selection、Mutation 與 Lineage。

6. **Optional Strong-model Reference**
   僅作 loop 外參考，不是 MVP 必要依賴，也不得把結果回流至演化流程。

比較必須控制：

- 相同題目
- 相同 hidden tests
- 相同或明確分層的請求預算
- 相同或明確分層的 Token 預算
- 相同最大 wall-clock budget
- 相同 Provider availability snapshot
- 候選順序隨機化
- Judge 盲化
- 重複執行次數

不得只拿 EOS 與單次弱模型比較，然後把額外計算量造成的改善歸功於演化。

# 10. Pilot 與量化成功條件

先設計 Pilot，再校準正式 Benchmark。

## 10.1 Pilot 建議

- 至少 20 個公開或合成程式任務
- 每種方法至少重複執行 3 次
- 使用 hidden tests
- 固定 Experiment Manifest
- 記錄模型可用性與時間快照

## 10.2 暫定正式成功門檻

規劃者可以調整數字，但必須提出證據與理由。預設門檻為：

- 正式 Benchmark 至少 50 個任務。
- EOS pass rate 相較 Big Pickle Single-pass 提升至少 10 個百分點。
- EOS pass rate 相較最佳 equal-budget baseline 提升至少 5 個百分點。
- EOS 不得依賴超出比較組設定的 Token、請求或時間預算。
- EOS 的 regression rate 必須低於 10%。
- 改善需在至少 3 次重複執行中具有一致方向。
- 若信賴區間重疊過大，只能標示為「尚無法確認」，不得宣稱成功。
- 若僅在少數題型有效，必須限制結論範圍。
- 即使美元成本為零，仍必須通過 Token、請求與延遲效率門檻。

失敗條件至少包括：

- 不優於最佳 equal-budget baseline。
- 改善只來自增加 Token 或請求數。
- 結果無法重現。
- Judge 選擇與 hidden tests 明顯背離。
- Population 很快收斂成近乎相同策略。
- 免費模型狀態改變後，實驗無法被清楚解釋。
- EOS 複雜度增加，但品質或效率沒有顯著收益。

# 11. 停止條件與預算控制

Hard Stop 至少包括：

- 達到 max_rounds
- 達到 max_agents
- 達到 max_requests
- 達到 token_budget
- 達到 time_budget
- 發生不可恢復錯誤
- Provider 不可用
- 模型不再符合 free-only policy
- 無合法 Mutation 可以執行

Early Stop 可以包括：

- 已通過所有 Hard Requirements 與 tests
- 多輪沒有可測量改善
- 新一輪品質退化
- Judge disagreement 無法下降
- 改善幅度低於額外資源成本
- Population 已收斂
- 所有候選都被 Hard Gate 淘汰

Agent 不得忽略或修改停止條件。

# 12. 技術限制

- Python 3.12+
- 優先使用標準函式庫
- 可使用 Pydantic
- 可使用 SQLite
- 模型介面必須抽象化
- 第一個 Model Adapter 支援 OpenAI-compatible API 與 OpenCode Zen
- 架構不得與單一 Provider 綁定
- 所有 Agent 執行必須留下 trace
- MVP 使用同步或序列模式
- 平行執行列為後續階段
- MVP 使用 CLI
- MVP 不需要 Web UI
- 不實作永久 daemon
- 不實作自動付費、儲值或 API 購買
- 不允許無限循環
- 不允許 Agent 任意執行 shell
- 不允許 Agent 修改 EOS 核心程式碼
- 不允許將 Secrets 或敏感資料寫入 Trace
- 核心流程必須可使用 Fake / Stub / Replay Model Adapter 確定性測試
- 不加入 MVP 不需要的微服務、訊息佇列、分散式系統或 Kubernetes
- 假設目前是 Greenfield Project；若 Repository 已有程式碼，規劃前先檢查並建立 gap analysis

# 13. 規劃必須涵蓋的內容

## 13.1 問題定義

說明：

- EOS 要解決什麼問題
- EOS 不解決什麼問題
- 核心研究假設
- MVP 成功條件
- MVP 失敗條件
- 與一般 Multi-Agent Framework 的差異
- 與 Self-refine、Best-of-N、固定工作流的差異
- 哪些結論只能由實驗證明

## 13.2 系統架構

提出：

- 模組切分
- 模組責任
- 模組輸入與輸出
- 模組依賴
- Control Flow
- Data Flow
- State Transition
- Error Flow
- Audit Flow
- 錯誤分類與重試策略
- Idempotency
- Resume / Recovery
- 停止條件
- 安全與權限邊界

每個複雜模組都必須說明其 MVP 必要性。

## 13.3 資料模型

至少定義：

- Task
- AgentRole
- AgentProfile
- PromptSpec
- ModelSpec
- ModelCapability
- ContextPolicy
- AgentRun
- Candidate
- TestResult
- EvaluationCriterion
- JudgeResult
- ExecutionStrategy
- StrategyGenome
- Population
- MutationProposal
- EvolutionDecision
- LineageRecord
- RoundState
- ExperimentManifest
- FinalResult
- ExecutionTrace

每個資料結構列出：

- 欄位名稱
- 資料型別
- 是否必要
- 欄位用途
- 建立者
- 讀取者
- 是否可被 Agent 修改
- 生命週期

## 13.4 專案目錄

提出完整但不過度設計的目錄，例如：

```text
eos/
├── README.md
├── pyproject.toml
├── config/
├── eos/
│   ├── core/
│   ├── schemas/
│   ├── providers/
│   ├── agents/
│   ├── evaluators/
│   ├── sandbox/
│   ├── evolution/
│   ├── context/
│   ├── policies/
│   ├── storage/
│   ├── orchestration/
│   └── cli/
├── tests/
├── benchmarks/
├── examples/
└── docs/
```

不得建立沒有實際責任的大量空資料夾。

## 13.5 開發階段

至少包含：

- Phase 0：問題、假設、Benchmark 與 Experiment Manifest
- Phase 1：資料模型、Model Adapter 與 Capability Probe
- Phase 2：單輪 Worker Runtime、Sandbox 與 Trace
- Phase 3：Deterministic Evaluator 與 In-loop Judge
- Phase 4：Strategy Genome、Selection、Mutation 與 Policy Engine
- Phase 5：多輪 Evolution Loop
- Phase 6：Final Synthesizer
- Phase 7：Equal-budget Baselines、Offline Benchmark 與重複實驗
- Phase 8：穩定性、成本控制與失敗恢復
- Phase 9：Heterogeneous Free-model Pool

每個階段列出：

- 目標
- 前置依賴
- 任務
- 輸出檔案
- 驗收條件
- 測試方式
- 主要風險
- 不在本階段處理的事項
- output_target

## 13.6 第一個 Vertical Slice

```text
輸入一個小型程式任務
→ Capability Probe
→ 建立 3 個初始角色或策略
→ 使用 Big Pickle 產生 3 個候選程式
→ 在 Sandbox 執行 hidden tests
→ 使用 2 個匿名化 In-loop Judges 評估
→ 產生多維度 Judge Results
→ 選出存活候選
→ 產生並批准 1 次合法 Mutation
→ 產生修正版或新候選
→ 再次執行 hidden tests
→ 產出最終答案
→ 保存完整 Trace、成本資料與 Lineage
→ Offline Evaluator 在 loop 外評估
```

明確列出：

- 執行步驟
- State Transition
- 所需類別
- 所需函式
- 所需設定檔
- 所需資料表
- 所需測試
- CLI 使用方式
- 預期輸出
- 預期 Trace
- 失敗時行為

## 13.7 測試策略

至少包括：

- Unit tests
- Schema validation tests
- Model Adapter contract tests
- Capability probe tests
- Mock model tests
- Replay model tests
- Judge determinism tests
- Budget enforcement tests
- Stop condition tests
- Mutation allowlist tests
- Prompt injection resistance tests
- Context isolation tests
- Sandbox escape resistance tests
- Trace completeness tests
- Resume / recovery tests
- End-to-end Vertical Slice test
- Benchmark reproducibility test

MVP 測試不得完全依賴真實 LLM API。

## 13.8 失敗模式

至少分析：

- 群體幻覺
- Agent 互相附和
- 相同模型造成相關性錯誤
- 評審偏見
- 模型身分偏見
- Prompt 洩漏
- Prompt injection
- Candidate 操控 Judge
- Context 污染
- Token / Request 成本失控
- 免費模型限流或下架
- Stealth model 行為漂移
- 無效迭代
- 答案品質退化
- Judge 能力弱於 Worker
- 角色名稱不同但行為相同
- Population 失去多樣性
- 過度複雜化
- 永不停止
- Reward hacking
- Benchmark 循環自證
- Benchmark overfitting
- 選擇性報告成功案例
- 無法重現先前結果
- Sandbox 安全問題

每個問題提供：

- 發生原因
- 偵測方式
- 預防方式
- 修復方式
- MVP 是否必須處理
- 若延後，延後到哪個階段

# 14. Task Card 格式

所有開發 Task Card 使用：

```yaml
task_id:
title:
objective:
dependencies:
inputs:
implementation_steps:
files_to_create_or_modify:
tests:
acceptance_criteria:
risks:
output_target:
```

每張 Task Card 必須：

- 可由單一 Coding Agent 接手
- 有明確完成條件
- 有可驗證輸出
- 不使用「完善系統」、「優化架構」等無法驗收的描述
- 包含 `output_target`

# 15. 輸出格式

```markdown
# EOS MVP Engineering Plan

## 1. Executive Summary
## 2. Decisions, Assumptions and Open Questions
## 3. Goals and Non-Goals
## 4. Core Hypothesis
## 5. Cost-efficiency Definition
## 6. Big Pickle / OpenCode Zen Experiment Constraints
## 7. MVP Scope and Evolution Boundary
## 8. Definition of Evolution
## 9. Architecture Overview
## 10. Module Responsibilities
## 11. Security and Authority Boundaries
## 12. Context and Memory Policy
## 13. Data Models
## 14. Control Flow, Data Flow and State Machine
## 15. Project Directory Structure
## 16. Development Phases
## 17. First Vertical Slice
## 18. Testing Strategy
## 19. Equal-budget Baselines
## 20. Evaluation and Benchmark Plan
## 21. Failure Modes and Mitigations
## 22. Risks and Trade-offs
## 23. Implementation Order
## 24. First 10 Development Task Cards
## 25. Definition of Done
## 26. Decision Log
## 27. Unresolved Research Questions
```

# 16. 工作規則

- 不要直接生成完整程式碼。
- 可以提供必要的介面草稿、Schema、State Machine 與 pseudocode。
- 不要假設多 Agent 一定優於單模型。
- 不要假設免費代表零成本。
- 不要假設 Big Pickle 永久免費、永久可用或底層身分固定。
- 不要把普通 Iterative Refinement、Self-refine 或 Best-of-N 稱為 Evolution。
- 不要以增加 Agent 數量作為預設解法。
- 不要用 Offline Benchmark 結果驅動同一次演化。
- 不要把 OpenCode CLI 與 EOS Runtime Model Adapter 混為一談。
- 每個複雜設計都必須說明必要性。
- 優先選擇可測試、可替換、可追蹤、可重現的設計。
- 發現需求矛盾時，記錄假設並做出合理決策。
- 不要省略測試、錯誤處理、Sandbox、權限控制與成本控制。
- 不要使用「使用 AI 優化結果」之類空泛描述。
- 每一項建議都必須能轉換為具體開發任務。
- 所有 Task Card 必須包含 `output_target`。
- 不得為展示架構能力而加入 MVP 不需要的微服務、訊息佇列、分散式系統或 Web UI。
- 所有 Benchmark 結論必須附帶限制、時間快照與適用範圍。
- 若 Big Pickle 不可用或不符合 free-only policy，計畫必須停止實驗或要求明確修改設定，不得自動產生付費。
- 最後列出目前仍未解決、需要進一步研究的問題。

現在請開始制定 EOS MVP 的完整工程計畫。

# EOS MVP Engineering Plan

> **文件性質**：工程計畫（不含完整實作程式碼）。本文提供 Schema、介面草稿、State Machine、Sequence/Flow 描述與 pseudocode。
> **Provider 快照**：`opencode/big-pickle`（OpenCode Zen），`pricing_assumption: currently_free_but_not_guaranteed`。
> **所有 Benchmark 結論皆為 provider-specific 與 time-bounded。**
> **Repository 狀態**：Greenfield（僅含本 prompt 檔案，無既有程式碼，無 commit）→ 不需 gap analysis。

---

## 1. Executive Summary

EOS（Evolution Operating System）是一個受控演化實驗平台，用來測試一個**尚未成立、必須實驗驗證**的假設：

> 多個弱／免費模型，透過受控的分工、競爭、批判、**程式驗證**、選擇、變異與多輪迭代，是否能在合理資源消耗下，產出接近或超越單次頂尖模型的結果。

MVP 把問題**刻意縮小**到最能被客觀驗證的領域——**程式碼任務**——因為可用 unit tests、exit code、schema validation 與 static analysis 取代弱模型的主觀裁判，避免 reward hacking 與 benchmark 自證。

MVP 的核心工程主張：

1. **可程式驗證的結果不交給 LLM 主觀判斷**（§5.1）。Deterministic Evaluator 是主要選擇依據；In-loop Judge 只在無法程式化時介入，且必須匿名化、多維度、盲化。
2. **演化個體是 `ExecutionStrategy`（策略）而非答案文字**。若只重寫答案，就只是 Self-refine，不是 Evolution。Genotype（策略配置）與 Phenotype（實際執行產物）嚴格分離。
3. **成本效率是多維度的**，不能因目前 API 免費就用「品質／美元」宣稱勝出。必須同時記錄 tokens、requests、latency、retries、quota。
4. **確定性 Policy Engine 是唯一能套用變更的元件**。LLM 只能提 Mutation Proposal；核心程式碼、安全規則、預算硬上限、工具權限不可被 Agent 修改。
5. **公平比較是結論成立的前提**。EOS 必須與 equal-budget baselines（Single-pass / Self-refine / Best-of-N / Fixed Multi-agent）比較，否則額外算力造成的改善不得歸功於「演化」。

MVP 交付一條可端到端運行的 **Vertical Slice**（§17）：輸入小型程式任務 → capability probe → 3 策略 → 3 候選 → sandbox hidden tests → 2 匿名 judges → 選擇 → 1 次合法 mutation → 重測 → final synthesis → 完整 trace + lineage → loop 外 offline evaluator。

**成功 = 在 equal-budget 下、跨題目與重複執行穩定、可重現地優於最佳 baseline，且通過 token/request/latency 效率門檻。** 未達到則誠實標記為「尚無法確認」。

---

## 2. Decisions, Assumptions and Open Questions

### 2.1 已定案決策（不重新丟回使用者）

| # | 決策 | 依據 |
|---|------|------|
| D1 | MVP 任務類型固定為程式碼任務 | 可自動驗證，降低裁判主觀性（§3.1） |
| D2 | 主要模型 `opencode/big-pickle`，經 OpenAI-compatible Adapter 呼叫 OpenCode Zen | §3.2 |
| D3 | 第一階段允許 Worker/Critic/Judge 全用 Big Pickle | 驗證「同模型 + 角色/流程」是否可測量改善（§3.3） |
| D4 | 演化個體 = `ExecutionStrategy` | §6.1 |
| D5 | 儲存用 SQLite（本地、單機、確定性可測） | §12 |
| D6 | Python 3.12+，標準庫優先 + Pydantic | §12 |
| D7 | MVP 同步／序列執行；介面預留併發但不實作 | §12 |
| D8 | CLI-only，無 Web UI、無 daemon、無自動付費 | §12 |
| D9 | Sandbox 用 subprocess + 資源限制 + 網路禁用（見 §2.2 A1） | §7.6 |

### 2.2 假設（Assumptions，需標記且可被推翻）

- **A1｜Sandbox 隔離層級**：MVP 第一版採 **OS 子行程隔離**（獨立工作目錄、無網路、CPU/mem/time 限制、指令 allowlist），**優先在 Linux/容器內執行**。Windows 開發機上以 Docker 容器作為 sandbox backend；若無 Docker，則**縮小任務範圍到純函式 + 禁止 import 外部/OS 模組的 AST 白名單檢查**，而非用不受控 shell 取代 sandbox（§7.6 硬性要求）。
- **A2｜Big Pickle 能力未知**：structured output / tool calling / seed / fingerprint 皆須 probe，缺者記 `unavailable`，不假造。
- **A3｜免費狀態暫時**：任何免費前提改變 → Hard Stop，不靜默切付費（§11）。
- **A4｜同模型多實例 ≠ 真多樣性**：第一階段結論不可外推到異質模型群體（§3.3）。
- **A5｜determinism 有限**：LLM 即使固定 seed 也可能非完全確定；因此可重現性靠 **Replay Adapter**（記錄→重放）而非依賴模型 determinism。

### 2.3 Open Questions（詳見 §27）

- Big Pickle 是否支援 `seed` / `logprobs` / structured output？（實測前 unknown）
- 弱模型 Judge 與 hidden tests 的一致性有多高？（Pilot 校準）
- 「策略演化」相對「Best-of-N + tests」是否有**額外**貢獻？（核心待驗證問題）

---

## 3. Goals and Non-Goals

### 3.1 Goals（MVP 必達）

- G1 端到端 Vertical Slice 可跑、可重現、留完整 trace/lineage。
- G2 Deterministic Evaluator（unit test/exit code/schema/static）為主要選擇依據。
- G3 `ExecutionStrategy` genome + Policy-gated mutation + lineage。
- G4 Equal-budget baselines（4 種）可執行並比較。
- G5 硬預算與停止條件不可被 Agent 繞過。
- G6 核心可用 Fake/Stub/Replay Adapter 做確定性測試（不依賴真實 API）。
- G7 Pilot（≥20 任務 × ≥3 重複）產出效率與品質報告。

### 3.2 Non-Goals（MVP 明確不做）

- N1 不做散文／主觀創作 benchmark（§3.1）。
- N2 不做並行／分散式排程、message queue、K8s、microservices。
- N3 不做 Web UI、永久 daemon、自動付費。
- N4 不讓 Agent 自主修改核心程式碼／安全規則／預算上限／工具權限。
- N5 不實作無限制永久個人記憶（只有 run-scoped / experiment history）。
- N6 不做異質模型自主演化（Manager/Judge/組織結構只設計成可替換介面，Phase 9 才擴充 pool）。
- N7 不宣稱底層模型身分；不把「多花資源 = 演化有效」。

---

## 4. Core Hypothesis

**H0（虛無假設）**：在 equal-budget 下，EOS 演化流程相對最佳簡單 baseline（Best-of-N + deterministic tests）**沒有**可重現的品質或效率優勢。

**H1（研究假設）**：EOS 的策略演化（population + selection + policy-gated mutation + lineage）能在 equal-budget、跨題目、重複執行下，產生**可測量、可重現、方向一致**的改善，且改善**不只**來自增加 token/request。

MVP 的任務是**嘗試推翻 H0**。若證據不足以推翻，誠實回報「尚無法確認」，不得選擇性報告成功案例（§13.8 failure mode）。

**只能由實驗證明的結論**（不得預設）：
- 演化流程本身（相對 Best-of-N）是否有邊際貢獻。
- 角色/prompt/context 差異是否造成**行為**差異而非只是名稱不同。
- 改善是否跨題型穩定，或僅限少數題型。

---

## 5. Cost-efficiency Definition

成本效率是**向量**，不是單一純量。每個 Run 記錄下列並在比較時全部呈現（禁止壓成無解釋的加權總分，§5.6）：

| 類別 | 指標 |
|------|------|
| 金錢 | monetary_cost（免費期 = 0，但仍記錄） |
| Token | input / output / total tokens |
| 請求 | request_count, retry_count |
| 時間 | wall-clock latency |
| 配額 | rate-limit / quota consumption |
| 上下文 | peak context size |
| 效率比 | quality per 1M tokens、quality per request、Δquality per additional token、Δquality per additional second |

**規則**：任何「EOS 更有效率」結論不得**僅**因目前 API 價格為零而成立（§2 原文）。免費期間主要以 **token / request / latency 效率門檻**判定，金錢維度僅作紀錄。

**Quality 定義（程式任務）**：主要 = hidden test **pass rate**（deterministic）；輔助 = 通過的 hard requirements 數、static/lint 違規數。Quality 不由 In-loop Judge 分數定義（judge 只做 loop 內選擇，不定義 offline quality，§5.3/5.4）。

---

## 6. Big Pickle / OpenCode Zen Experiment Constraints

- C1 **每個 Run 快照**：provider、model_id、model_version、model_fingerprint、availability_snapshot_at；缺者記 `unavailable`（不假造）。
- C2 **不假設底層身分固定**；不把推測的底層模型名稱當事實。
- C3 **啟動前 capability + availability probe**（structured output / tool calling / seed / temperature / token usage / fingerprint）。
- C4 **不靜默切付費**：Big Pickle 不可用或不再免費 → Hard Stop + 明確要求人為修改 manifest。
- C5 **資料衛生**：免費期資料可能被用於改善模型 → 禁止提交機密程式碼、私人資料、API Key、Secrets、公司專有內容；benchmark 只用公開/合成/專建無敏感題目。
- C6 **結論標記**：所有 benchmark 結論標 provider-specific + time-bounded + availability snapshot。
- C7 **Adapter 抽象**：不得把 provider 名稱／免費狀態／能力硬編碼為永久事實。
- C8 **Dev Harness ≠ Runtime Adapter**：OpenCode CLI/TUI 用於協助開發；EOS runtime 一律經抽象 OpenAI-compatible Model Adapter 呼叫 OpenCode Zen API。

---

## 7. MVP Scope and Evolution Boundary

### 7.1 可演化（受控範圍）
角色配置、Agent prompt、候選解法、任務拆解策略、上下文選擇、執行順序、合法工作流參數、generation parameters、**模型指派欄位**（即使第一階段只有一個實際模型）。

### 7.2 僅可替換介面、不自主演化
Manager 實作、Judge 實作、組織結構、核心終止策略、核心安全規則、EOS 核心程式碼。

### 7.3 硬邊界（不可被任何 Agent 修改）
核心程式碼、安全規則、Secrets、預算硬上限、系統權限、Sandbox 規則、Trace/Audit 規則、Provider 自動付費設定。

> LLM 可提修改**建議**（Mutation Proposal），但變更一律經確定性 **Policy Engine** 驗證與套用（§5.13）。

---

## 8. Definition of Evolution

### 8.1 Individual = `ExecutionStrategy`
可被選擇/淘汰的個體。包含：role set、prompt versions、context policy、task decomposition、workflow steps、revision policy、generation parameters、model assignment。

### 8.2 Genotype vs Phenotype
- **Genotype**：`StrategyGenome`——可變配置（見 §8.3）。
- **Phenotype**：該策略實際執行後的候選程式、test results、成本、trace。

> **禁止只演化答案文字卻宣稱工作流已演化。** 判別法：diff 是否落在 genome 欄位（策略）而非只在候選文字（答案）。

### 8.3 Strategy Genome（草稿）
```yaml
genome_id: str
parent_genome_ids: [str]
role_set: [RoleRef]
prompt_versions: {role_id: prompt_hash}
model_assignments: {role_id: model_ref}
context_policy: ContextPolicyRef
task_decomposition: DecompositionSpec
workflow_steps: [WorkflowStep]
revision_policy: RevisionPolicy
generation_parameters: {temperature, top_p, max_tokens, seed?}
```

### 8.4 Population
每輪由 N 個 genome 構成（N 受 token/request/agent 預算限制，見 §11）。MVP 建議 N=3。Population 大小 = `min(configured_N, budget_allows)`。

### 8.5 Mutation（allowlist）
改 prompt 變數／替換角色／增刪一角色／改 context 可見範圍／改任務拆解／改合法工作流參數／改 generation parameters／改模型指派欄位。**每種 mutation 有 schema 與合法值域，Policy Engine 逐一驗證。**

### 8.6 Selection（依序，非單一總分）
1. Hard requirements 2. Deterministic test results 3. Security/policy violations 4. Constraint compliance 5. Pairwise preference（judge）6. Pareto dominance 7. token/request/latency 成本 8. Diversity preservation。

### 8.7 Lineage
每個新個體記錄：parent genome、mutation proposal、mutation 原因、實際套用變更、test/eval 結果、是否存活至下輪。

### 8.8 普通修訂 vs 真正演化（關鍵區別）
| | Self-refine（普通修訂） | EOS Evolution |
|---|---|---|
| 變的對象 | 答案文字 | 策略配置（genome 欄位） |
| 選擇依據 | 模型自我判斷 | deterministic tests + 多維 blind judge + Pareto |
| 是否留 lineage | 否 | 是（parent→child + 證據） |
| 是否有 population | 否 | 是（多個並存、競爭、淘汰） |
| 變更把關 | 無 | Policy Engine allowlist |

---

## 9. Architecture Overview

### 9.1 模組地圖
```
                 ┌────────────────────────┐
     CLI ──────► │ Evolution Orchestrator │ ◄─── Experiment Manifest (frozen)
                 └───────────┬────────────┘
        ┌────────────┬───────┼───────┬─────────────┬───────────────┐
        ▼            ▼       ▼       ▼             ▼               ▼
  Task Manager  Capability Role/Strategy  Worker   Evaluator     Evolution
                Probe       Generator     Runtime  System        Engine
                    │                        │      ┌──┴──┐          │
                    ▼                        ▼      │ A B C│          ▼
              Model Adapter ◄────────────────┘   Det Judge Off   Policy Engine
                    │                                            (deterministic)
                    ▼                                                 │
             OpenCode Zen API           Sandbox Test Runner           ▼
                                                                Final Synthesizer
                          ┌───────────────────────────────────────────┘
                          ▼
              State / Trace / Experiment Store (SQLite)
```

### 9.2 五種 Flow（§8 要求）

**Control Flow**：Orchestrator 驅動 state machine（§14），呼叫各模組，執行硬預算檢查與停止條件，決定是否進 Final Synthesis。模組間無旁路呼叫。

**Data Flow**：Task → strategies → candidates → test results → judge results → selection → mutation proposals → policy-approved changes → next population。**Offline evaluator 的輸出永不回流到同一 Run**（§5.4，單向）。

**State Transition**：見 §14 state machine（INIT→PROBE→GENERATE→EXECUTE→EVALUATE→JUDGE→SELECT→MUTATE→(loop|STOP)→SYNTHESIZE→DONE，加 ERROR/RECOVER）。

**Error Flow**：分類錯誤（transient / provider-unavailable / budget-exceeded / policy-violation / sandbox-failure / fatal）→ 有限重試（僅 transient）→ 記錄 → 必要時 Hard Stop → 保存可恢復狀態。

**Audit Flow**：每個決策（選擇/淘汰/變異/停止）寫 append-only trace，含理由、證據、lineage、config/prompt/context hash；trace 不含明文 secrets。

### 9.3 複雜模組的必要性說明
| 模組 | MVP 為何必要 |
|------|------|
| Policy Engine | 唯一能防 Agent 修改核心/預算/權限的把關（§5.13）；沒有它整個安全模型崩潰 |
| Capability Probe | Big Pickle 能力未知，seed/structured/tool 都要實測，否則假設會污染結論（§6 C3） |
| Sandbox | 程式任務必須執行不可信程式碼；不可用 shell 取代（§7.6） |
| Blind Judge 匿名化 | 防模型身分偏見與候選順序偏見（§5.16） |
| Replay Adapter | 沒有它就無法確定性測試核心（§12） |
| Lineage store | 沒有它無法區分演化 vs 修稿（§8.8），也無法 audit |

---

## 10. Module Responsibilities

| 模組 | 輸入 | 輸出 | 不做的事 |
|------|------|------|---------|
| **Evolution Orchestrator** | Experiment Manifest, Task | Run/Round state transitions, Final trigger | 不生成答案、不評分 |
| **Task Manager** | User coding task | 結構化 `Task`（含 hard_requirements, test_command, budgets, baseline_config） | 不解題 |
| **Role/Strategy Generator** | Task, fallback templates | 初始 `StrategyGenome` × N | 不固定唯一清單（可 mutate） |
| **Model Adapter + Capability Probe** | model_ref, request | response + metadata + capability report | 不硬編碼 provider/免費/能力；不靜默切付費 |
| **Worker Runtime** | genome, task, context | `Candidate`（程式碼，視為不可信）+ usage/trace | 不直接執行程式（送 sandbox）；不併發（MVP） |
| **Sandbox Test Runner** | candidate code, test_command | stdout/stderr/exit/test report | 不允許網路、不掛 secrets、不用任意 shell |
| **Evaluator: Deterministic** | candidate, test report | pass/fail per requirement, static/lint, constraint | 不主觀判斷 |
| **Evaluator: In-loop Judge** | 匿名候選集 | 多維 JudgeResult, pairwise pref, mutation 建議 | 不輸出單一總分；不看 offline 結果 |
| **Evaluator: Offline** | final answers, hidden tests, ground truth | benchmark 指標 | 結果**不回流** loop |
| **Evolution Engine** | population, eval results | selection 決策, mutation proposals, next population | 不直接套用變更（交 Policy Engine） |
| **Policy Engine** | mutation proposal | approved/rejected + 套用合法變更 | 只批 allowlist；拒改核心/預算/權限 |
| **Final Synthesizer** | 存活候選, judge/test 證據 | 單一 final answer + 證據 + 風險 | 不重引未通過必要測試的程式（除非重測合格） |
| **State/Trace Store** | 所有事件 | 持久化 + resume 支援 | 不存明文 secrets/token |

---

## 11. Security and Authority Boundaries

### 11.1 權限矩陣
| 動作 | LLM/Agent | Policy Engine | 人（manifest） |
|------|:---:|:---:|:---:|
| 提 mutation proposal | ✅ | – | – |
| 套用 allowlist mutation | ❌ | ✅ | – |
| 修改核心程式碼 | ❌ | ❌ | ✅（repo commit） |
| 修改安全規則/sandbox 規則 | ❌ | ❌ | ✅ |
| 修改預算硬上限 | ❌ | ❌ | ✅ |
| 修改工具權限上限 | ❌ | ❌ | ✅ |
| 觸發 shell/檔案修改 | ❌（需 policy 批准且僅限 sandbox allowlist） | ✅（受控） | – |
| 切換付費 provider | ❌ | ❌ | ✅（明確） |

### 11.2 不可信輸入原則
候選答案、程式碼、Agent 輸出**一律視為不可信**。未經 Policy Engine 批准不得觸發 shell/檔案/工具。所有 Agent 輸出經 schema 驗證後才進入下游。

### 11.3 Prompt injection 防線
候選/judge 輸出中的指令**不具權限**；Policy Engine 只認結構化欄位，不執行自然語言指令。Judge 看到的候選經匿名化與順序隨機化（§5.16）。

### 11.4 預算硬上限（不可繞過）
`max_rounds, max_agents, max_requests, token_budget, time_budget` 存於 frozen manifest，Orchestrator 在每次模組呼叫前後檢查，超限即 Hard Stop（§11 停止條件）。

---

## 12. Context and Memory Policy

### 12.1 可見性矩陣（預設）
| 資訊 | Worker | In-loop Judge | Final Synthesizer |
|------|:---:|:---:|:---:|
| 原始需求 | ✅ | ✅ | ✅ |
| 其他候選內容 | ❌（隔離，防附和） | ✅（匿名+隨機序） | ✅（存活者） |
| 其他 Agent 身分/角色名 | ❌ | ❌（盲化） | ❌ |
| Judge 回饋 | 僅經 policy 選為 parent 後、以 mutation 形式 | – | ✅（多維結果） |
| Offline benchmark 結果 | ❌ | ❌ | ❌ |
| Deterministic test 證據 | 自己的 | ✅ | ✅ |

### 12.2 記憶層級（MVP）
- **Run-scoped memory**：單次 Run 內共享（受可見性矩陣限制）。
- **Round state**：本輪 population + 決策。
- **Experiment history**：跨 Run 的 manifest/結果（唯讀給分析）。
- **Prompt registry**：prompt 版本 + hash。
- **Candidate lineage**：parent→child 圖。

### 12.3 禁止
- 不做不受限永久個人記憶。
- 錯誤內容污染防治：候選隔離 + judge 匿名 + test 為主依據 + failed 候選不進 Final（除非重測合格）。

---

## 13. Data Models

> 型別：Pydantic models。`agent_mutable` 欄位嚴格受限；標 ❌ 者 Agent 永不可改。生命週期：E=Experiment, R=Run, Rd=Round, A=append-only。

### 13.1 核心模型（欄位表）

**Task**
| 欄位 | 型別 | 必要 | 用途 | 建立者 | 讀取者 | Agent可改 | 生命週期 |
|---|---|:---:|---|---|---|:---:|:---:|
| task_id | str | ✅ | 主鍵 | TaskManager | all | ❌ | E |
| task_type | str | ✅ | 固定 "coding" | TaskManager | Orchestrator | ❌ | E |
| goal | str | ✅ | 目標描述 | user | Worker | ❌ | E |
| input | dict | ✅ | 輸入規格 | user | Worker | ❌ | E |
| constraints | [str] | ✅ | 限制 | user | Evaluator | ❌ | E |
| deliverables | [str] | ✅ | 交付物 | user | Synthesizer | ❌ | E |
| output_target | str | ✅ | 產出落點 | user | Synthesizer | ❌ | E |
| evaluation_criteria | [Criterion] | ✅ | 評估準則 | user | Evaluator | ❌ | E |
| hard_requirements | [str] | ✅ | 硬門檻 | user | Evaluator | ❌ | E |
| test_command | str | ✅ | sandbox 測試指令 | user | Sandbox | ❌ | E |
| ground_truth_ref | str? | – | offline 用 | user | OfflineEval | ❌ | E |
| allowed_tools | [str] | ✅ | 工具白名單 | user | Policy | ❌ | E |
| forbidden_actions | [str] | ✅ | 禁止動作 | user | Policy | ❌ | E |
| max_rounds/max_agents/max_requests/token_budget/time_budget | int/num | ✅ | 硬上限 | manifest | Orchestrator | ❌ | E |
| baseline_configuration | dict | ✅ | 對照設定 | manifest | Benchmark | ❌ | E |

**AgentRole**：role_id, name, objective, responsibilities, input_scope, context_visibility, allowed_tools, forbidden_actions, expected_output, success_criteria。建立者=RoleGenerator；讀取=Worker/Policy；`agent_mutable`：僅 name/objective/responsibilities/context_visibility 在 mutation allowlist 內、經 policy；生命週期 R。

**AgentProfile**：實例化的 role+model+prompt+context 綁定。agent_run 對應。生命週期 Rd。

**PromptSpec**：prompt_id, role_id, version, template, variables, prompt_hash。registry 管理；不可就地改，只能新版本。生命週期 E（append）。

**ModelSpec**：model_ref, provider, model_id, endpoint, auth_ref(不存明文), default_params。生命週期 E。

**ModelCapability**：model_ref, supports_structured_output, supports_tool_calling, supports_seed, supports_temperature, exposes_token_usage, exposes_fingerprint, probed_at, raw_probe_evidence；缺者 `unavailable`。生命週期 E（每次實驗重驗）。

**ContextPolicy**：policy_id, visibility_rules(見 §12.1), cross_round_retention, isolation_rules。生命週期 R。

**AgentRun**：見 §7.10 完整欄位（experiment_id…timestamp）。append-only。生命週期 A。

**Candidate**：candidate_id, genome_id, round_id, artifact(code, **不可信**), produced_by_agent_run, content_hash, status。生命週期 Rd（存活者延續）。

**TestResult**：test_result_id, candidate_id, test_command, stdout, stderr, exit_code, per_requirement_pass:[{req,pass}], static_analysis, resource_violations, is_deterministic=true。生命週期 A。

**EvaluationCriterion**：criterion_id, name, kind(deterministic|judge), spec, weight?(僅供呈現不做總分決策)。生命週期 E。

**JudgeResult**：見 §7.8B 完整欄位（judge_result_id…recommended_action）。append-only。生命週期 A。

**ExecutionStrategy / StrategyGenome**：見 §8.3。建立者=StrategyGenerator/EvolutionEngine；`agent_mutable`：僅 allowlist 欄位經 policy；生命週期 R/E（genome 存 experiment）。

**Population**：population_id, round_id, genome_ids:[str], size, budget_snapshot。生命週期 Rd。

**MutationProposal**：mutation_proposal_id, target_genome_id, proposed_changes, reason, supporting_evidence, expected_benefit, risk, proposed_by(judge/engine)。**由 LLM 提、Policy 審**。生命週期 A。

**EvolutionDecision**：decision_id, round_id, kept:[genome], eliminated:[genome+reason], mutations_applied:[id], rationale, evidence_refs。append-only。生命週期 A。

**LineageRecord**：見 §8.7。parent_genome, mutation_proposal, applied_changes, eval_results, survived:bool。append-only。生命週期 A。

**RoundState**：round_id, run_id, index, phase(state machine), population_id, budget_used, status。生命週期 Rd（可 resume）。

**ExperimentManifest**（frozen）：experiment_id, task_ref, model_pool(凍結), budgets, baselines, repetition_count, availability_snapshot, seeds, created_at。**建立後不可改**。生命週期 E。

**FinalResult**：見 §7.11 完整欄位（final_answer…lineage_summary）。生命週期 R。

**ExecutionTrace**：trace_id, run_id, event_type, payload_hash, refs, timestamp；append-only；**不含明文 secrets/token**。生命週期 A。

### 13.2 Per-run 紀錄（§7.10 強制欄位）
```yaml
experiment_id, run_id, round_id, agent_run_id, parent_ids,
provider, model_id, model_version, model_fingerprint, availability_snapshot_at,
prompt_version, prompt_hash, config_hash, context_hash,
generation_parameters, random_seed,
input_tokens, output_tokens, request_count, latency, retry_count,
monetary_cost, quota_metadata, status, error, timestamp
```

---

## 14. Control Flow, Data Flow and State Machine

### 14.1 State Machine
```
[INIT]
  │ load frozen manifest, open run
  ▼
[PROBE] ── availability/capability fail ──► [HARD_STOP]
  │ ok
  ▼
[GENERATE_STRATEGIES]  (N genomes)
  ▼
[EXECUTE_WORKERS] ──► produce candidates (untrusted)
  ▼
[SANDBOX_TEST] ──► TestResult (deterministic, primary)
  ▼
[DETERMINISTIC_EVAL] ── all hard-fail ──► maybe [EARLY_STOP]
  ▼
[BLIND_JUDGE]  (anonymized, randomized order, multi-dim)
  ▼
[SELECT]  (§8.6 ordered gates, Pareto, diversity)
  ▼
[MUTATE_PROPOSE] ─► Policy Engine ─ reject ─► drop proposal
  │ approve (allowlist only)
  ▼
[BUILD_NEXT_POPULATION]
  ▼
 budget/stop check ── continue ──► back to [EXECUTE_WORKERS]
  │ stop
  ▼
[FINAL_SYNTHESIS]
  ▼
[DONE] ──(loop 外, 另一 process)──► [OFFLINE_EVALUATE]

any state ──error──► [ERROR] ─ classify ─► retry(transient) | [HARD_STOP] | [RECOVER→resume last checkpoint]
```

### 14.2 Idempotency & Resume
- 每個 state transition 前後寫 checkpoint（RoundState + append-only trace）。
- 每步以 (run_id, round_id, phase, deterministic key) 冪等；重跑不重複計費（Replay Adapter 命中快取）。
- Resume：讀最後成功 checkpoint，從下一 phase 續跑。

### 14.3 Error 分類與重試
| 類別 | 處置 |
|------|------|
| transient（timeout/5xx/rate-limit-soft） | 有限重試（指數退避，計入 retry_count 與預算） |
| provider-unavailable | Hard Stop（不切付費） |
| budget-exceeded | Hard Stop |
| policy-violation | 拒絕該操作、記錄、繼續 |
| sandbox-failure | 該候選標 fail，不中止 Run |
| fatal（bug/資料損毀） | Hard Stop + 保存狀態供人工檢查 |

---

## 15. Project Directory Structure

```text
eos/
├── README.md
├── pyproject.toml                # Python 3.12+, deps: pydantic (+stdlib)
├── config/
│   ├── manifest.example.yaml     # Experiment Manifest 範本
│   └── budgets.example.yaml
├── eos/
│   ├── core/                     # Orchestrator, state machine, budget guard
│   ├── schemas/                  # 所有 Pydantic models (§13)
│   ├── providers/                # Model Adapter, capability probe, fake/stub/replay
│   ├── agents/                   # Role/Strategy generator, Worker runtime
│   ├── evaluators/               # deterministic / judge / offline
│   ├── sandbox/                  # Test runner backend (docker/ast-guard)
│   ├── evolution/                # Population, genome, selection, mutation
│   ├── context/                  # ContextPolicy, memory, prompt registry
│   ├── policies/                 # Policy Engine, mutation allowlist
│   ├── storage/                  # SQLite store, trace, migrations
│   ├── orchestration/            # Run/Round drivers, resume, final synth
│   └── cli/                      # argparse/typer entrypoints
├── tests/                        # unit/contract/replay/e2e (§18)
├── benchmarks/                   # baselines + harness + tasks
├── examples/                     # sample coding tasks + manifests
└── docs/                         # this plan, ADRs, schemas doc
```
> 每個資料夾都有實際責任，無空殼。併發相關子模組（scheduler/queue）**不建立**，介面預留即可。

---

## 16. Development Phases

> 每 Phase：目標／前置／任務／輸出檔／驗收／測試／風險／不做事項／output_target。

### Phase 0 — 問題、假設、Benchmark、Manifest
- 目標：凍結研究假設、成功/失敗門檻、baseline 定義、Experiment Manifest schema。
- 前置：無。
- 任務：撰寫 hypothesis doc；定義 quality metric；設計 manifest schema；建 example manifest。
- 輸出檔：`docs/hypothesis.md`, `eos/schemas/manifest.py`, `config/manifest.example.yaml`。
- 驗收：manifest 可被載入並凍結（immutable）；成功/失敗門檻可量化。
- 測試：schema validation test；manifest immutability test。
- 風險：門檻設太寬 → 假陽性。
- 不做：任何模型呼叫。
- output_target：`docs/`, `config/`, `eos/schemas/`。

### Phase 1 — 資料模型 + Model Adapter + Capability Probe
- 目標：全部 §13 Pydantic models；OpenAI-compatible Adapter；Fake/Stub/Replay Adapter；capability probe。
- 前置：Phase 0。
- 任務：實作 schemas；Adapter 介面 + OpenCode Zen impl；probe（structured/tool/seed/usage/fingerprint）；缺者記 `unavailable`。
- 輸出檔：`eos/schemas/*`, `eos/providers/{adapter,opencode,fake,replay,probe}.py`。
- 驗收：Fake/Replay 可確定性回放；probe 對真實 provider 產出 capability report。
- 測試：schema tests, adapter contract tests, probe tests, replay determinism test。
- 風險：Big Pickle 不支援 seed/structured → 記錄並調整流程。
- 不做：真實 API 依賴於單元測試。
- output_target：`eos/schemas/`, `eos/providers/`, `tests/`。

### Phase 2 — 單輪 Worker Runtime + Sandbox + Trace
- 目標：跑通「策略→候選→sandbox 測試→trace」。
- 前置：Phase 1。
- 任務：Worker runtime（序列）；Sandbox backend（docker 或 AST-guard fallback，§2.2 A1）；SQLite trace store。
- 輸出檔：`eos/agents/worker.py`, `eos/sandbox/*`, `eos/storage/*`。
- 驗收：候選在 sandbox 執行 hidden tests，得 exit/report；trace 完整、無明文 secret。
- 測試：sandbox escape resistance, network-block test, trace completeness, budget enforcement。
- 風險：sandbox 隔離不足 → 縮任務範圍。
- 不做：多輪、演化。
- output_target：`eos/agents/`, `eos/sandbox/`, `eos/storage/`。

### Phase 3 — Deterministic Evaluator + In-loop Judge
- 目標：兩類 evaluator；judge 匿名化 + 多維 + 無單一總分。
- 前置：Phase 2。
- 任務：deterministic（test/exit/schema/static/constraint）；judge（匿名+隨機序，輸出 JudgeResult）。
- 輸出檔：`eos/evaluators/{deterministic,judge}.py`。
- 驗收：judge 對候選匿名化；輸出多維 + pairwise，不含單一總分。
- 測試：judge determinism test（同輸入穩定）, anonymization test, dimension-not-collapsed test。
- 風險：judge 弱於 worker → Pilot 量測一致性。
- 不做：offline evaluator 回流。
- output_target：`eos/evaluators/`。

### Phase 4 — Genome + Selection + Mutation + Policy Engine
- 目標：演化資料結構 + 選擇 + policy-gated mutation。
- 前置：Phase 3。
- 任務：StrategyGenome；selection（§8.6 gates + Pareto + diversity）；mutation allowlist；Policy Engine。
- 輸出檔：`eos/evolution/*`, `eos/policies/*`。
- 驗收：非法 mutation 被拒；合法 mutation 套用並留 lineage。
- 測試：mutation allowlist test, policy rejection test, pareto selection test, lineage integrity test。
- 風險：allowlist 太寬 → 核心被改。
- 不做：多輪迴圈整合。
- output_target：`eos/evolution/`, `eos/policies/`。

### Phase 5 — 多輪 Evolution Loop
- 目標：Orchestrator 串起完整 state machine + 停止條件 + resume。
- 前置：Phase 4。
- 任務：round loop, budget guard, stop conditions, checkpoint/resume。
- 輸出檔：`eos/core/*`, `eos/orchestration/*`。
- 驗收：預算/停止不可繞過；kill 後可 resume。
- 測試：stop condition tests, resume/recovery tests, no-infinite-loop test。
- 風險：population 快速收斂 → diversity 機制。
- 不做：final synthesis 品質最佳化。
- output_target：`eos/core/`, `eos/orchestration/`。

### Phase 6 — Final Synthesizer
- 目標：從存活候選產單一 final answer + 證據 + 風險。
- 前置：Phase 5。
- 任務：合併/去重/拒絕 hard-gate 淘汰主張；不重引未通過測試程式（除非重測）。
- 輸出檔：`eos/orchestration/synthesizer.py`。
- 驗收：FinalResult schema 完整；被拒主張列於 rejected_claims。
- 測試：synthesizer no-reintroduce-failed test, schema completeness。
- 風險：重引 failed code → 硬性重測 gate。
- 不做：benchmark。
- output_target：`eos/orchestration/`。

### Phase 7 — Equal-budget Baselines + Offline Benchmark + 重複
- 目標：4 baseline + EOS 在相同題目/hidden tests/預算下比較 + 重複執行。
- 前置：Phase 6。
- 任務：實作 Single-pass/Self-refine/Best-of-N/Fixed-workflow；offline evaluator（loop 外）；重複與統計。
- 輸出檔：`benchmarks/*`。
- 驗收：所有方法共用 manifest；offline 結果不回流；產出效率+品質報告含信賴區間。
- 測試：benchmark reproducibility test, budget-parity test, no-feedback-leak test。
- 風險：預算不對等 → 結論失效。
- 不做：異質模型。
- output_target：`benchmarks/`, `docs/`.

### Phase 8 — 穩定性、成本控制、失敗恢復
- 目標：長跑穩定、quota 監控、失敗恢復強化。
- 前置：Phase 7。
- 任務：rate-limit 處理、retry 上限、部分失敗降級、trace 稽核工具。
- 輸出檔：`eos/core/budget.py`(強化), `docs/runbook.md`。
- 驗收：注入故障後可恢復且帳目正確。
- 測試：fault injection, quota exhaustion, partial failure。
- 風險：quota 用盡靜默失敗 → 明確 Hard Stop。
- output_target：`eos/core/`, `docs/`.

### Phase 9 — Heterogeneous Free-model Pool
- 目標：加入其他當期免費模型，pool 動態探測並凍結進 manifest。
- 前置：Phase 8。
- 任務：多 provider adapter；model pool probe；per-model capability freeze。
- 輸出檔：`eos/providers/pool.py`, manifest 擴充。
- 驗收：pool 在實驗開始凍結；缺模型記 unavailable；不假設永久存在。
- 測試：pool freeze test, model-unavailable handling。
- 風險：相關性錯誤仍存在 → 報告限制。
- output_target：`eos/providers/`, `config/`.

---

## 17. First Vertical Slice

### 17.1 流程（§13.6）
```
小型程式任務（例：實作 pure function `merge_intervals`）
→ Capability Probe（Big Pickle: seed/structured/usage）
→ 建 3 個初始策略（角色/prompt/decomposition 各異）
→ Worker 產 3 個候選程式
→ Sandbox 執行 hidden tests
→ Deterministic Eval（per-requirement pass）
→ 2 個匿名 In-loop Judges（多維 + pairwise）
→ Select 存活候選（gates→Pareto→diversity）
→ 產 1 個合法 Mutation → Policy 批准
→ 產修正/新候選 → 再測 hidden tests
→ Final Synthesizer → 單一答案 + 證據 + lineage
→ 完整 trace/成本存 SQLite
→（另一 process）Offline Evaluator 評估
```

### 17.2 State Transition
`INIT→PROBE→GENERATE(3)→EXECUTE→SANDBOX→DET_EVAL→JUDGE(2 blind)→SELECT→MUTATE_PROPOSE→POLICY→BUILD_NEXT→EXECUTE→SANDBOX→DET_EVAL→(stop: round=2)→FINAL_SYNTHESIS→DONE`。

### 17.3 所需元件
- **類別**：`Orchestrator, TaskManager, CapabilityProbe, StrategyGenerator, WorkerRuntime, SandboxRunner, DeterministicEvaluator, BlindJudge, EvolutionEngine, PolicyEngine, FinalSynthesizer, TraceStore, ReplayAdapter/OpenCodeAdapter`。
- **函式（pseudocode 簽章）**：
```python
def run_slice(manifest: ExperimentManifest) -> FinalResult: ...
def probe(model_ref) -> ModelCapability: ...
def gen_strategies(task, n:int) -> list[StrategyGenome]: ...
def execute(genome, task, ctx) -> Candidate: ...
def sandbox_test(candidate, test_cmd) -> TestResult: ...
def judge_blind(anon_candidates) -> list[JudgeResult]: ...
def select(candidates, test_results, judge_results) -> list[Candidate]: ...
def propose_mutation(survivors) -> MutationProposal: ...
def policy_apply(proposal) -> ApplyResult: ...   # allowlist only
def synthesize(survivors, evidence) -> FinalResult: ...
```
- **設定檔**：`config/manifest.example.yaml`（含 budgets, seeds, hidden test ref, baseline_config）。
- **資料表**：experiment, run, round, agent_run, candidate, test_result, judge_result, mutation_proposal, evolution_decision, lineage, final_result, trace（§13）。
- **測試**：見 §18 e2e slice test（用 Replay Adapter，不打真實 API）。

### 17.4 CLI 使用
```bash
eos probe --manifest config/manifest.example.yaml
eos run   --manifest config/manifest.example.yaml --task examples/merge_intervals.yaml
eos benchmark --manifest ... --methods single,self_refine,best_of_n,fixed,eos --repeat 3
eos offline-eval --run <run_id>          # loop 外
eos trace --run <run_id>                 # 稽核
```

### 17.5 預期輸出 / Trace / 失敗行為
- **輸出**：`FinalResult`（final_answer, confidence, supporting_candidates, evidence, rejected_claims, unresolved_issues, known_risks, budget_summary, lineage_summary）。
- **Trace**：每 agent_run 全欄位（§13.2）+ 每決策理由/證據/lineage。
- **失敗**：provider 不可用→Hard Stop；候選全 fail→early stop 並回報無解；預算超限→Hard Stop + checkpoint。

---

## 18. Testing Strategy

| 測試類 | 目的 | 不依賴真實 API |
|------|------|:---:|
| Unit tests | 各函式邏輯 | ✅ |
| Schema validation | Pydantic models | ✅ |
| Model Adapter contract | Adapter 介面契約 | ✅（fake） |
| Capability probe | probe 正確分類/記 unavailable | ✅（stub） |
| Mock model | 流程不打真 API | ✅ |
| Replay model | 錄製→重放確定性 | ✅ |
| Judge determinism | 同輸入穩定輸出 | ✅（replay） |
| Budget enforcement | 超限即停 | ✅ |
| Stop condition | hard/early stop 生效 | ✅ |
| Mutation allowlist | 非法變更被拒 | ✅ |
| Prompt injection resistance | 候選內指令無權限 | ✅ |
| Context isolation | 可見性矩陣落實 | ✅ |
| Sandbox escape resistance | 無網路/無逃逸 | ✅ |
| Trace completeness | 全欄位、無明文 secret | ✅ |
| Resume/recovery | kill 後續跑 | ✅ |
| E2E Vertical Slice | 全流程（Replay Adapter） | ✅ |
| Benchmark reproducibility | 相同 manifest→相同結果 | ✅ |

> **MVP 測試不得完全依賴真實 LLM API**（§12）。真實 API 只在標記為 `@live` 的隔離測試中，需明確 opt-in。

---

## 19. Equal-budget Baselines

| # | 方法 | 設定 |
|---|------|------|
| 1 | Big Pickle Single-pass | 單次回答 |
| 2 | Big Pickle Self-refine | 同模型自批自修，相近 request/token 預算 |
| 3 | Big Pickle Best-of-N | 相同候選數 N + 相近 token 預算，用 deterministic tests 選 |
| 4 | Fixed Multi-agent Workflow | 固定角色固定流程，**無** strategy mutation |
| 5 | EOS Evolution | population + selection + mutation + lineage |
| 6 | (Optional) Strong-model Reference | 僅 loop 外參考，凍結模型/prompt/參數，單獨記成本，**不回流** |

**控制變因**：相同題目、相同 hidden tests、相同或明確分層的 request/token/wall-clock 預算、相同 provider availability snapshot、候選順序隨機化、judge 盲化、重複執行次數。

**禁止**：只拿 EOS vs 單次弱模型，把額外算力改善歸功演化（§9 原文）。**關鍵對照 = EOS vs Best-of-N**（兩者都用 N 候選 + tests，差別只在「演化 vs 隨機取樣」）。

---

## 20. Evaluation and Benchmark Plan

### 20.1 Pilot（先於正式 benchmark）
- ≥20 個公開/合成程式任務，每方法 ≥3 重複，用 hidden tests，凍結 manifest，記模型可用性+時間快照。
- 目的：校準門檻、量測 judge↔hidden-test 一致性、估變異。

### 20.2 正式成功門檻（暫定，可調需附證據）
- ≥50 任務。
- EOS pass rate 相較 Single-pass **≥ +10pp**。
- EOS pass rate 相較最佳 equal-budget baseline **≥ +5pp**。
- EOS 不得超出比較組 token/request/time 預算。
- EOS regression rate **< 10%**。
- 改善在 ≥3 重複方向一致。
- 信賴區間重疊過大 → 標「尚無法確認」，不宣稱成功。
- 僅少數題型有效 → 限制結論範圍。
- 即使美元=0，仍須通過 token/request/latency 效率門檻。

### 20.3 失敗條件
不優於最佳 equal-budget baseline／改善只來自增 token/request／不可重現／judge 與 hidden tests 明顯背離／population 快速收斂／免費狀態變動後無法解釋／複雜度增但無顯著收益。

### 20.4 報告規則
所有結論附：限制、時間快照、provider、適用題型範圍、信賴區間。禁止選擇性報告成功案例。

---

## 21. Failure Modes and Mitigations

> 每項：原因／偵測／預防／修復／MVP 必處理？／延後階段。

| 失敗模式 | 原因 | 偵測 | 預防 | 修復 | MVP必處理 |
|---|---|---|---|---|:---:|
| 群體幻覺 | 候選互見+附和 | judge vs hidden-test 背離率 | worker 候選隔離 | 加 deterministic gate 權重 | ✅ |
| Agent 互相附和 | 共享上下文 | 候選相似度高 | 隔離+匿名 | 提高 diversity 選擇 | ✅ |
| 同模型相關錯誤 | 單一模型 | 錯誤共現 | 承認限制；Phase9 pool | 標記結論範圍 | 部分（承認）→P9 |
| 評審偏見 | 順序/長度偏好 | 位置效應統計 | 隨機序+匿名 | 重評 | ✅ |
| 模型身分偏見 | judge 看得到身分 | — | 盲化 | — | ✅ |
| Prompt 洩漏 | prompt 進候選輸出 | 掃描 marker | context 隔離 | 撤該候選 | ✅ |
| Prompt injection | 候選含指令 | policy 結構化解析 | 只認欄位不執行 NL | 拒絕 | ✅ |
| Candidate 操控 judge | 候選嵌評分指令 | judge 輸出異常 | 匿名+結構化 | 丟棄 | ✅ |
| Context 污染 | 錯誤內容跨傳 | lineage 追蹤 | failed 不進 Final | 隔離 | ✅ |
| Token/Request 失控 | 迴圈失控 | budget guard | 硬上限 | Hard Stop | ✅ |
| 免費模型限流/下架 | provider 變動 | availability probe | Hard Stop 政策 | 人工改 manifest | ✅ |
| Stealth model 漂移 | 底層換模型 | fingerprint/日期快照 | 每 run 快照 | 標 time-bounded | ✅ |
| 無效迭代 | 無新資訊 | 多輪無改善 | early stop | 停止 | ✅ |
| 品質退化 | 壞 mutation | 新輪 pass↓ | 保留精英 | 回退 | ✅ |
| Judge 弱於 Worker | 模型能力 | Pilot 一致性 | 以 det tests 為主 | 降 judge 權重 | ✅ |
| 角色名異行為同 | 名稱≠行為 | 輸出差異度量 | 驗證實際貢獻 | 淘汰無效角色 | ✅ |
| Population 失多樣 | 收斂 | 相似度指標 | diversity 選擇 | 注入變異 | ✅ |
| 過度複雜化 | 為架構而架構 | 複雜度vs收益 | MVP 邊界 | 砍 | ✅ |
| 永不停止 | 無停止條件 | round guard | hard stop | 強制停 | ✅ |
| Reward hacking | optimize 代理指標 | hidden test vs judge | 用 hidden tests | 換 metric | ✅ |
| Benchmark 自證 | loop 用到 offline | 資料流稽核 | 單向、offline 隔離 | 廢該結論 | ✅ |
| Benchmark overfitting | 題目洩漏 | held-out | hidden tests | 換題 | ✅ |
| 選擇性報告 | 只報成功 | 全量報告規則 | 強制附限制 | 補全 | ✅ |
| 無法重現 | 非確定 | replay 比對 | Replay Adapter | 修 seed/replay | ✅ |
| Sandbox 安全 | 逃逸/網路 | escape test | 隔離+無網 | 縮任務 | ✅ |

---

## 22. Risks and Trade-offs

| 風險 | 取捨 | 決策 |
|------|------|------|
| Big Pickle 能力/免費不確定 | 綁定 vs 抽象 | 抽象 Adapter + probe + Hard Stop 政策 |
| 同模型無真多樣性 | 進度 vs 嚴謹 | 第一階段做，但結論限縮 + P9 擴 pool |
| Sandbox 在 Windows 開發機受限 | 安全 vs 便利 | Docker backend；無則縮任務到 AST-guard 純函式 |
| LLM 非確定 | 可重現 vs 真實 | Replay Adapter 保證核心可測 |
| 演化 vs Best-of-N 邊際貢獻可能為零 | 假設 vs 事實 | 明列為待驗證；可能回報「未確認」 |
| 序列執行慢 | 簡單 vs 快 | MVP 序列，介面預留併發 |

---

## 23. Implementation Order

1. Phase 0（manifest + hypothesis + 門檻）
2. Phase 1（schemas + Adapter + Fake/Replay + probe）
3. Phase 2（worker + sandbox + trace）→ **可跑「策略→候選→測試」**
4. Phase 3（deterministic + blind judge）
5. Phase 4（genome + selection + policy mutation）
6. Phase 5（多輪 loop + stop + resume）→ **Vertical Slice 完成（§17）**
7. Phase 6（final synthesizer）
8. Phase 7（baselines + offline benchmark + 重複）→ **可產比較結論**
9. Phase 8（穩定性/成本/恢復）
10. Phase 9（heterogeneous pool）

> 里程碑：Phase 3 末可 demo 單輪；Phase 5 末 Vertical Slice 端到端；Phase 7 末首份 equal-budget 報告。

---

## 24. First 10 Development Task Cards

```yaml
task_id: EOS-001
title: Experiment Manifest schema + immutability
objective: 定義並凍結 ExperimentManifest（budgets/baselines/seeds/pool/snapshot）
dependencies: []
inputs: §13 ExperimentManifest 欄位, §11 budgets
implementation_steps:
  - 定義 Pydantic ExperimentManifest
  - 實作 load + freeze（載入後不可變）
  - 提供 manifest.example.yaml
files_to_create_or_modify: [eos/schemas/manifest.py, config/manifest.example.yaml]
tests: [schema validation, immutability raises on mutate]
acceptance_criteria: 載入範例 manifest 成功；任何 mutate 拋錯
risks: 欄位遺漏預算 → 補齊 §11
output_target: eos/schemas/, config/
```
```yaml
task_id: EOS-002
title: Core data schemas (Task, Candidate, TestResult, JudgeResult, Genome, Lineage, Trace)
objective: 建立 §13 全部核心 Pydantic models 與 agent_mutable 標記
dependencies: [EOS-001]
inputs: §13 欄位表
implementation_steps:
  - 逐一定義 models + 型別 + required
  - 標 agent_mutable 白名單欄位
  - content/config/context hash 工具
files_to_create_or_modify: [eos/schemas/*.py]
tests: [schema validation, agent_mutable enforcement]
acceptance_criteria: 全 model 驗證通過；非白名單欄位不可由 mutation 改
risks: 欄位漂移 → 以 §13 為單一真相
output_target: eos/schemas/
```
```yaml
task_id: EOS-003
title: Model Adapter interface + OpenCode Zen impl
objective: OpenAI-compatible Adapter，記錄 request params + response metadata
dependencies: [EOS-002]
inputs: §7.4, §6
implementation_steps:
  - 定義 Adapter ABC（generate, usage, metadata）
  - OpenCode Zen impl（endpoint, auth_ref 不存明文）
  - timeout + 有限重試 + 錯誤分類
files_to_create_or_modify: [eos/providers/adapter.py, eos/providers/opencode.py]
tests: [contract test with fake transport]
acceptance_criteria: 契約測試通過；缺 metadata 記 unavailable；不硬編免費/能力
risks: provider 格式差異 → 適配層隔離
output_target: eos/providers/
```
```yaml
task_id: EOS-004
title: Fake / Stub / Replay Adapter
objective: 確定性測試不依賴真實 API
dependencies: [EOS-003]
inputs: §12, §18
implementation_steps:
  - Fake（可程式化回應）
  - Replay（錄製 request→response，key by hash）
files_to_create_or_modify: [eos/providers/fake.py, eos/providers/replay.py]
tests: [replay determinism：同輸入同輸出]
acceptance_criteria: Replay 命中快取零 API 呼叫；核心測試可全綠
risks: hash key 不穩 → 正規化 request
output_target: eos/providers/
```
```yaml
task_id: EOS-005
title: Capability & Availability Probe
objective: 探測 structured/tool/seed/temperature/usage/fingerprint + availability
dependencies: [EOS-003]
inputs: §7.4, §6 C3
implementation_steps:
  - 逐能力發探測請求
  - 產 ModelCapability，缺者 unavailable
  - availability check（provider 可用性快照）
files_to_create_or_modify: [eos/providers/probe.py]
tests: [probe classification with stub responses]
acceptance_criteria: 產出 capability report；不可用→回報且觸發 Hard Stop 路徑
risks: 誤判能力 → 保守記 unavailable
output_target: eos/providers/
```
```yaml
task_id: EOS-006
title: Sandbox Test Runner
objective: 受控執行不可信候選程式跑 hidden tests
dependencies: [EOS-002]
inputs: §7.6, §2.2 A1
implementation_steps:
  - backend：Docker（無網路、CPU/mem/time 限、暫存目錄、指令 allowlist）
  - fallback：AST-guard 純函式（禁外部/OS import）
  - 保存 stdout/stderr/exit/report；測後清理
files_to_create_or_modify: [eos/sandbox/runner.py, eos/sandbox/backends/*]
tests: [network-block, resource-limit, escape resistance]
acceptance_criteria: 惡意候選無法連網/逃逸；TestResult 完整
risks: 無 Docker → 縮任務範圍（不可用 shell 取代）
output_target: eos/sandbox/
```
```yaml
task_id: EOS-007
title: SQLite Store + append-only Trace
objective: 持久化 §13 全表 + 每 agent_run §13.2 欄位；無明文 secret
dependencies: [EOS-002]
inputs: §7.10
implementation_steps:
  - schema/migrations
  - append-only trace writer + secret 過濾
  - resume 讀取介面
files_to_create_or_modify: [eos/storage/store.py, eos/storage/migrations/*]
tests: [trace completeness, no-plaintext-secret, resume read]
acceptance_criteria: 全欄位落庫；trace 掃描無 secret；可讀最後 checkpoint
risks: secret 洩漏 → 寫入前過濾器 + 測試
output_target: eos/storage/
```
```yaml
task_id: EOS-008
title: Worker Runtime (sequential)
objective: 依 genome 實例化 agent，產候選，記 usage/trace，隔離上下文
dependencies: [EOS-003, EOS-006, EOS-007]
inputs: §7.5, §12
implementation_steps:
  - 綁定 role+model+prompt+context
  - 執行 + timeout + usage 紀錄
  - 候選標記為 untrusted，送 sandbox
files_to_create_or_modify: [eos/agents/worker.py]
tests: [context isolation, usage recorded, untrusted handling]
acceptance_criteria: 產 Candidate + AgentRun trace；不直接執行程式
risks: 上下文洩漏 → 可見性矩陣測試
output_target: eos/agents/
```
```yaml
task_id: EOS-009
title: Deterministic Evaluator + Blind In-loop Judge
objective: det eval（test/exit/static/constraint）；judge 匿名+多維+無單一總分
dependencies: [EOS-006, EOS-008]
inputs: §7.8 A/B, §5.16
implementation_steps:
  - deterministic：per-requirement pass, static/lint, resource violation
  - judge：候選匿名化+順序隨機化，輸出 JudgeResult（多維+pairwise）
files_to_create_or_modify: [eos/evaluators/deterministic.py, eos/evaluators/judge.py]
tests: [judge determinism, anonymization, no-single-score, dimension preserved]
acceptance_criteria: judge 不含單一總分；候選匿名；det 結果為主依據
risks: judge 弱 → 以 det 為主 + Pilot 量測
output_target: eos/evaluators/
```
```yaml
task_id: EOS-010
title: Policy Engine + Mutation allowlist
objective: 唯一套用變更之處；只批 allowlist；拒改核心/預算/權限
dependencies: [EOS-002]
inputs: §5.13, §7.9, §11
implementation_steps:
  - 定義 mutation allowlist + 各 mutation schema/值域
  - validate(proposal) → approve/reject + reason
  - apply 僅限合法欄位；寫 lineage
files_to_create_or_modify: [eos/policies/engine.py, eos/policies/allowlist.py]
tests: [reject core/budget/permission changes, approve valid mutation, lineage written]
acceptance_criteria: 非法變更 100% 被拒並記錄；合法變更套用且留 lineage
risks: allowlist 太寬 → 預設拒絕、白名單顯式
output_target: eos/policies/
```

---

## 25. Definition of Done

MVP「完成」須全部滿足：
- ✅ Vertical Slice（§17）可端到端跑，用 Replay Adapter 確定性通過 e2e 測試。
- ✅ 4 個 equal-budget baselines 可執行並與 EOS 在同 manifest 下比較。
- ✅ Deterministic evaluator 為主要選擇依據；judge 匿名+多維+無單一總分。
- ✅ Policy Engine 拒絕所有非法變更（核心/預算/權限/sandbox 規則）。
- ✅ 硬預算與停止條件不可被 Agent 繞過；可 resume。
- ✅ Trace 完整、含 §13.2 全欄位、無明文 secret；lineage 可還原 parent→child。
- ✅ Offline evaluator 在 loop 外、結果不回流。
- ✅ Pilot（≥20 任務 ×≥3 重複）報告產出，含限制/時間快照/信賴區間。
- ✅ §18 測試全綠且不依賴真實 API（`@live` 除外）。
- ✅ 所有結論標記 provider-specific + time-bounded；未達門檻誠實標「未確認」。

---

## 26. Decision Log

| ID | 決策 | 替代方案 | 理由 |
|----|------|---------|------|
| DL1 | 演化個體 = ExecutionStrategy | 演化答案文字 | 避免退化成 Self-refine（§8.8） |
| DL2 | Deterministic tests 為主選擇依據 | 靠 judge 分數 | 降主觀偏誤、防 reward hacking（§5.1） |
| DL3 | 無單一加權總分 | 加權總分 | 保留多維、可解釋（§5.6） |
| DL4 | Policy Engine 唯一套變更 | Agent 直接改 | 安全邊界（§5.13, §11） |
| DL5 | Replay Adapter 保可重現 | 依賴模型 determinism | LLM 非確定（§2.2 A5） |
| DL6 | Sandbox：Docker，fallback AST-guard | 不受控 shell | §7.6 硬性要求 |
| DL7 | 序列執行 | 併發 | MVP 簡單、可測；介面預留（§12） |
| DL8 | SQLite 本地 | 外部 DB/服務 | 單機、確定性、無過度設計（§12） |
| DL9 | 免費不可用→Hard Stop | 靜默切付費 | §6 C4 |
| DL10 | 關鍵對照 = EOS vs Best-of-N | EOS vs 單次弱模型 | 隔離「演化」邊際貢獻（§9） |

---

## 27. Unresolved Research Questions

1. **Big Pickle 是否支援 seed / structured output / tool calling / logprobs？** 探測前 unknown；影響可重現性與 judge 結構化程度。
2. **弱模型 In-loop Judge 與 hidden tests 的一致性有多高？** 若過低，judge 幾乎無用，選擇應幾乎全靠 deterministic tests。
3. **策略演化相對 Best-of-N + tests，是否有可測量的邊際貢獻？** 這是 H1 的核心；可能結論為「無」。
4. **同模型多實例能否產生足夠行為多樣性？** 或錯誤高度相關使 population 迅速收斂。
5. **改善是否跨題型穩定，或僅限特定題型（如純函式）？** 決定結論的適用範圍。
6. **在美元=0 下，token/request/latency 效率門檻應如何定？** Pilot 校準。
7. **Stealth model 漂移如何量測與補償？** fingerprint 常 unavailable 時，僅能靠日期快照 + 定期重跑 baseline。
8. **Sandbox 在無 Docker 環境的任務縮減範圍，是否使 benchmark 失去代表性？** 需在報告標明限制。
9. **Diversity preservation 的具體度量（AST 距離？行為距離？）** 尚未定，影響 selection §8.6 第 8 項。
10. **異質免費模型 pool（Phase 9）加入後，相關性錯誤是否顯著下降？** 第一階段無法回答。

---

*本計畫為工程規劃文件，不含完整實作。所有 benchmark 結論在提出時皆須附帶：限制、時間快照、provider 身分、適用題型範圍與信賴區間。若 Big Pickle 不可用或不符 free-only policy，計畫要求停止實驗並由人為明確修改 manifest，系統不得自動產生付費。*

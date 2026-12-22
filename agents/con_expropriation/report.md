# P5 约束 Agent 报告：征用/产权/行政摩擦（con_expropriation）

- 日期：2026-12-22 ｜ 引擎副本：`agents/con_expropriation/engine/china_macro_model_p5.py`
- 范围边界：只读共享规范/引擎/P4 快照；未改 P4/P3/共享根/其他 Agent 目录；未推 git；未写论文全文；未读其他 Agent 报告。
- P5 基准设定：`chi_endog=False, sCap=0, trans_share=1, ration_finance=True, T=80`；`flight_tau=flight_theta=0, tax_capture_erosion=0, ai_levy=0, eta=0.40, phi_max=0.65, transfer_design=existing`；其余沿用引擎默认。

## 1. 摩擦参数与扫描网格

| 摩擦维度 | 网格 | 作用口径（spec §2） |
|---|---|---|
| `theta_max`（征用/产权上限） | [1.00, 0.75, 0.50, 0.25] | `theta_use = min(theta_requested, theta_max)`；θ 请求=1.0 时记录 `theta_eff` 与截断标记 |
| `gov_loss`（国有股权治理/行政效率损失） | [0, 0.10, 0.25, 0.40] | 乘在 `equity_div = θ_eff(1-τ^K)q·cap_inc·(1-gov_loss·θ_eff)` |
| `eta_theta`（公共股权对增长额外抑制） | [0, 0.10, 0.20, 0.30] | `g_eff = gG(1-eta·τ^K - eta_theta·θ_use)` |

复合情景：

| 情景 | theta_max | gov_loss | eta_theta |
|---|---|---|---|
| ideal（理想上界） | 1.00 | 0.00 | 0.00 |
| mild（轻度摩擦） | 0.75 | 0.10 | 0.10 |
| moderate（中度） | 0.50 | 0.25 | 0.20 |
| severe（重度） | 0.25 | 0.40 | 0.30 |

路线网格：
- **A kappa**：gA [0.145, 0.30, 0.60, 1.00, 1.50] × κ [0, 0.50, 1.00] × μ_TM [0.30, 0.50, 0.80]，`tau_K=0.15`。
- **B tax**：τ^K [0, 0.25, 0.50, 0.75, 1.00] × gA 五档 × μ_TM [0.30, 0.50, 0.80]，`theta=0`。
- **C equity**：τ^K [0, 0.15, 0.50, 0.75, 1.00] × θ [0, 0.15, 0.50, 0.75, 1.00] × gA 五档，μ_TM=0.50，叠加上述 caps/losses。
- 另在 C 路做三组单维敏感性扫描（theta_max / gov_loss / eta_theta 各四档，θ=1 请求，τ^K=0.15）。

## 2. 账本闭合核验（spec §8 硬条件）

| 核验项 | 结果 |
|---|---|
| `ledger_gap_max`（全网格最大值） | **0.000e+00**（≤1e-8 断言通过） |
| `B_gov/Y` 最大值 | 0.730（≤ dCap=0.73） |
| `H_debt/Y` 最大值 | 0.000（sCap=0，无软信贷存量，≤ hCap=0.05） |
| 重复记账检查 | tax/equity 模式下未再单独计入 P4 `tax/levy/ration_budget`；`A_t = tax_cap + equity_div + levy`，分解见 `tax_cap_arr/equity_div_arr/levy` |
| 债务崩 / 社会崩 | debt_crash=0 行，social_crash=0 行 |

引擎内嵌 parity 自检：vs 权威引擎 full-absorption，max|diff|=4.44e-16，**PASS**。

## 3. 网格规模与产物

- 总行数 **1040**（A 180 / B 300 / C 500 / 敏感性 60）；成功 637，失败 **403**（失败行全部保留于 `failures.csv`，未删除成功点）。
- 产物：
  - `outputs/constraint_grid.csv`（全网格主表，含 spec 要求的全部列）
  - `outputs/frontier.csv`（各路线/情景/gA 最低可行融资水平）
  - `outputs/failures.csv`（全部失败行 + 失败门 + 失败类别）
  - `figs/theta_max_sensitivity.png`、`figs/ideal_vs_friction.png`、`figs/failure_gate_map.png`、`figs/friction_decomposition.png`
  - `logs/run.log`、`params.json`、`SHA256SUMS.txt`

## 4. 主结果：三路 × 情景阶段二成功率

| 情景 | A kappa | B tax | C equity |
|---|---|---|---|
| ideal | 0.444（20/45） | 0.400（30/75） | **0.840（105/125）** |
| mild | 0.444（20/45） | 0.400（30/75） | **0.840（105/125）** |
| moderate | 0.444（20/45） | 0.400（30/75） | 0.768（96/125） |
| severe | 0.444（20/45） | 0.400（30/75） | **0.600（75/125）** |

要点：
1. **A/B 路成功率在四个情景间完全不变**——`theta_max/gov_loss/eta_theta` 在 kappa 外生口径与 tax 口径下不激活（tax 路 `theta_use=0`）。A/B 的失败门是财政缺口（Ω）与消费地板（econ），**不是征用约束**。
2. **C 路成功率随摩擦加重单调下滑**：84% → 84% → 76.8% → 60%；重度情景下四成股权融资单元不能闭合配给账本。
3. 理想上界内，C 路 θ=1 请求全部成功，`A_end/GDP=1.000`（无劳动稳态下公共索取可达全部资本收入）；摩擦下这一上界被逐步压掉。

## 5. θ=1 请求：截断、theta_eff 与补偿需求

### 5.1 theta_max 敏感性（C 路，τ^K=0.15，gov_loss=0，eta_theta=0）

| theta_max | θ_eff（请求 1.0） | 截断 | 成功率 | Ω_min | Ω 均值 | equity_div/GDP 均值 | A_end/GDP 均值 |
|---|---|---|---|---|---|---|---|
| 1.00 | 1.00 | 否 | 1.00 | 2.146 | 2.432 | 0.850 | 1.000 |
| 0.75 | 0.75 | 是 | 1.00 | 1.690 | 1.915 | 0.638 | 0.787 |
| 0.50 | 0.50 | 是 | 1.00 | 1.234 | 1.398 | 0.425 | 0.575 |
| 0.25 | 0.25 | 是 | **0.20** | **0.778** | 0.881 | 0.212 | 0.362 |

- 产权上限压到 0.25 时，股权渠道只剩约两成资本收入进入公共账本；Ω_min 跌破 1，低 gA 单元先失败。
- 截断是**硬截断**：请求 θ>theta_max 的边际部分完全不进入 `equity_div`，Ω 随 θ_eff 走平台，不随请求值上升（见 5.4）。

### 5.2 gov_loss 与 eta_theta 分解（θ=1，τ^K=0.15，theta_max=1）

| gov_loss | Ω_min | 成功率 | | eta_theta | Ω_min | 成功率 |
|---|---|---|---|---|---|---|
| 0.00 | 2.146 | 1.00 | | 0.00 | 2.146 | 1.00 |
| 0.10 | 1.964 | 1.00 | | 0.10 | 2.119 | 1.00 |
| 0.25 | 1.690 | 1.00 | | 0.20 | 2.092 | 1.00 |
| 0.40 | 1.416 | 1.00 | | 0.30 | 2.066 | 1.00 |

- **gov_loss 对 Ω 的侵蚀远强于 eta_theta**：治理损失直接削股权分红，0.40 档把 Ω_min 从 2.15 压到 1.42；eta_theta 走增长渠道，本区间内 Ω 仅小幅回落。
- 单看任一维度、theta_max=1 时，Ω 仍 ≥1；真实压力来自三摩擦叠加（moderate/severe），而非单维。

### 5.3 中度/重度下，θ=1 需要什么补偿/配套

θ=1 请求在各情景下恢复 Ω≥1 所需的最低 τ^K（C 路，按 gA）：

| 情景 | gA=0.145 | gA=0.30 | gA=0.60 | gA=1.00 | gA=1.50 |
|---|---|---|---|---|---|
| ideal | 0 | 0 | 0 | 0 | 0 |
| mild | 0 | 0 | 0 | 0 | 0 |
| moderate | 0 | 0 | **0.15** | **0.15** | **0.15** |
| severe | **0.50** | **0.50** | **0.50** | **0.50** | **0.50** |

补偿结论：
1. **轻度摩擦**：股权渠道 alone 可闭合账本，无需资本税补偿。
2. **中度摩擦**（θ_max=.5, gov_loss=.25, eta_theta=.2）：低 gA 仍可靠股权；gA≥0.6 单元需 τ^K≥0.15 补缺口；被产权上限截掉的那半公共股权份额，只能由资本税或其他 levy 替代。
3. **重度摩擦**（θ_max=.25, gov_loss=.4, eta_theta=.3）：股权渠道只交付 22.5% 的资本收入（end GDP 口径）；**τ^K≥0.50 才能在全部 gA 档恢复 Ω≥1**，τ^K=0.15 普遍不够。此时即便 Ω≥1，`A_end/GDP` 在 τ^K=.5 档仅约 0.61，离“全部资本收入归公”（A=Y，需 τ^K=1 或 θ=1 且 q=1）仍有距离。
4. **配套机制**（模型内可对应项）：① 提高 θ_max 等价于放松产权/征用约束——θ_max 从 .25 提到 .50，成功率从 20% 回到 100%（5.1）；② 压低 gov_loss（专业化治理、透明分红、监督机制）保住股权分红基数；③ eta_theta 的增长抑制需过渡期补偿投资/TFP 对冲；④ 若制度上 θ_max 无法放松，缺口必须显式转到资本税/AI levy 等其他账户，不能留在股权账上假装覆盖。

### 5.4 截断平台与非单调观察

- C 路 severe、τ^K=.5：Ω 随 θ 请求上升到 θ_eff 上限后走平（gA=0.145：θ=0→1.41，θ=.15→1.57，θ=.5/.75/1.0 均=1.65）；请求值继续加码不产生边际公共索取。
- 全网格未发现 Ω 对 τ^K 或 θ 的反向（非单调）反转；B 路 Ω 随 τ^K 单调上升（τ=.25 多数仍 <1，τ=.5 起闭合）。记录在案的边界/平台：theta_max 截断平台、τ^K=0/θ=0 零索取角点（minC 跌到 0.03–0.15，econ 门）。

## 6. 失败门分类：征用约束 vs 财政/消费

失败行类别（`failures.csv` 的 `failure_class`）：

| 路线 | expropriation_cap | governance_loss | growth_suppression | fiscal_gap | consumption_floor | 合计 |
|---|---|---|---|---|---|---|
| A kappa | 0 | 0 | 0 | 60 | 40 | 100 |
| B tax | 0 | 0 | 0 | 120 | 60 | 180 |
| C equity | 40 | 63 | 0 | 20 | 0 | 123 |

判别口径：
- **征用/产权约束失败**（仅 C 路）：
  - `expropriation_cap`（40 行）：θ 请求被 theta_max 硬截断，截断后 Ω<1；失败主因是产权上限堵住股权渠道，不是税基或消费。
  - `governance_loss`（63 行）：未截断但 gov_loss 削薄股权分红导致 Ω<1；属行政/治理摩擦，财政补偿可部分对冲。
  - `growth_suppression`：本批复合情景中未单独成类（eta_theta 与 gov_loss/theta_max 叠加出现，已并入 governance/fiscal 记录）；单维扫描见 5.2。
- **财政缺口失败**（fiscal_gap，200 行）：A/B 路低 κ/低 τ 单元 + C 路理想边界低索取单元；公共索取小于配给净账单，与征用摩擦无关。
- **消费地板失败**（consumption_floor，100 行）：minC<Cmin=0.30；μ_TM=0.30 档集中出现，属交付/分配通道问题，不是征用约束。

## 7. 局限与待办

1. 本批 `flight_tau/flight_theta=0、erosion=0、ai_levy=0`；资本外逃/税基侵蚀由另一个约束 Agent 叠加，本报告 Ω 未含外逃扣减。
2. 过渡路径（5/10/20/30 年 τ/θ path）未在本分路展开；θ_max 与 gov_loss 的路径动态留待过渡路径 Agent 与 organizer 复算。
3. C 路 `governance_loss` 与 `growth_suppression` 在复合情景下捆绑出现，单维贡献以 5.2 扫描为准；分解到路径情景需后续专项。
4. 所有数值来自隔离副本引擎复跑；parity 与账本闭合断言见 §2，复现命令：`python3 run_grid.py`（目录 `agents/con_expropriation/`）。

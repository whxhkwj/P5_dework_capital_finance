# P5 Phase 3 研究规范：统一引擎、可行路径集与最优路径

日期：2026-12-23  
工作区：`/home/user/p2_work/P5_work_20261222/phase3_20261223/`  
只读基线：Phase 1（`results/P5_panorama/`）、Phase 2（`phase2_20261223/`，含 `results/canonical/`）全部文件不改；Phase 3 产物全部写在 `phase3_20261223/` 内。

---

## 0. 目标与硬设定

Phase 2 用五个独立结构模型分别回答了资本、买断、全球、交付、政治五道门，但五个模型各算各的，`T_dual` 实现不一致、`minC` 口径不一，只能事后用 canonical 层对齐。Phase 3 要回答：

> **把五道门放进同一个引擎，`θ→1` 的可行路径集合是什么？在同口径下哪条路最接近最优？如果可行集为空，是哪道门在卡、改参数还是必须扩展模型？**

贯穿三问（每份报告必须逐条回答）：
1. **有没有路**：当前参数区间内，是否存在从现状过渡到 `sCap=0, ES=EW=0, trans_share=1, θ=1` 的路径，满足全部硬门；
2. **哪条更好**：可行路径在同口径向量上的 Pareto 前沿与最优候选，比较 `T_tax/T_equity/T_mixed/T_buyout` 与过渡顺序/年限；
3. **卡在哪**：若可行集为空或很窄，绑定门是什么；该门对哪个参数敏感；调参能打开还是必须扩展模型（列出需要的新机制）。

硬设定不变：
- `sCap=0, ES=0, EW=0, trans_share=1`；`C_floor=0.30`；`θ` 与 `τ^K` 允许 0→1，`θ=1`（或等效 `claim_eff=1`）是基准终局。
- 过渡必须显式：`θ_t`、`τ_t`、交付能力 `μ_t`、债务、通胀、时滞逐年演化；禁止一夜到 1（无补偿征用仅作对照行）。
- 不为了迎合 `θ=1` 调参；失败、崩溃、非单调、敏感区全部保留。
- 不写论文全文、不投稿、不推 git、不改 Phase 1/2 文件。

---

## 1. Canonical 口径（引擎内建，不是事后对齐）

以下定义在引擎源码层面写死，所有 Agent 不得改：

| 项目 | 定义 | 说明 |
|---|---|---|
| 公共索取 | `claim_eff_t = 1-(1-τ_t)(1-θ_t) = τ_t + θ_t(1-τ_t)` | 税与股权的并集，永不 >1 |
| 股权口径 | `equity_base = after_tax`：`equity_div_t = θ_t(1-τ_t)·q_t·π_t` | `τ=1` 时股权分红为 0 |
| 终局标签 | `T_tax(τ=1,θ=0)`、`T_equity(τ=0,θ=1)`、`T_mixed(τ,θ∈(0,1))`、`T_buyout(θ_t→1 路径)` | **不设 `T_dual` 制度**；`τ=1,θ=1` 只在会计极限检查行出现，`regime_rank_eligible=False` |
| 消费地板 | `minC_ratio = min_t C_t / C_floor`，`minC_floor_pass = minC_ratio ≥ 1` | 不再输出裸 `minC` 作判据 |
| 账本 | `ledger_gap_max ≤ 1e-8`，逐年政府预算恒等式闭合 | 买断支出、债务利息、通胀、治理、公共投资全部进预算 |
| 状态 | `feasible_structural`（`viable` ∧ `Omega_min≥1` ∧ `minC_floor_pass`）/ `accounting_only`（`phase2_success` ∧ ¬`viable`）/ `infeasible` | `viable` 含引擎内的结构/政治门，`binding_gate` 必填 |

---

## 2. 阶段与 Agent

### 阶段 0（其他全部依赖）：`p3_engine`

建唯一引擎 `phase3_20261223/shared/p5_unified.py`，一个 `simulate(params, policy) -> paths, summary` 接口，整合 Phase 2 五个模型的最小机制：

1. **资本/投资**：`K^M`（移动）、`K^F`（不可移动基础设施）、`D`（数据/土地/频谱固定因子）；`Y_t`、`I_t` 由税后/股权后净回报驱动；`K_{t+1}=(1-δ)K_t+I_t`。
2. **资本流动**：移动份额 `m_t`，relocation 由净回报差经 logit/调整成本决定，`q_reloc` 分项输出；制度 {unilateral, coordination, fragmented, capital_control} 影响协调覆盖份额与效率折扣。
3. **公共所有权/买断**：国民财富基金 `F_t`、`θ_t` 路径、买断价 `(1+premium)·Δθ·V_t`、顺序 {tax-first, buyout-first, mixed, expropriation(对照)}；治理成本 `gov_cost(θ)`、公共投资效率 `eff_pub`、挤出/挤入 `crowd`。
4. **交付**：设计 {universal, existing, NIT, public_goods, combo}；`μ_design`、`leak`、`omit`、覆盖率、申领时滞、桥接；`C_t` 由实际到账转移生成。
5. **政治/时滞**：观测/立法/实施时滞 `lag`；`compensation_credibility`、`stability_index`、`capital_cooperation`、`administrative_capacity` 四个可计算约束，阈值显式。
6. **财政**：债务动态、利息、上限 `dCap`；通胀（可选铸币税）；`B_gov0>dCap` 债务门。
7. **canonical 列**直接由引擎输出（§1），另输出 `q_admin/q_reloc/q_gov` 分项、`realization_gap`。

**必须交付的验证（缺一不可）：**
- `outputs/engine_selftest.csv`：会计极限（`q=1,gov_loss=0` 下 `T_tax`、`T_equity` 的 `A_end/GDP=1`）、`τ=1` 时 `equity_div=0`、`minC_ratio` 在三档下随 μ 单调、账本逐年闭合；
- `outputs/phase2_replication.csv`：在**重叠情景**上与 Phase 2 五个 Agent 的 `model_grid.csv`/`zoo_rows.csv` 对照（至少 capital base/low/high 的四个终局、buyout low 的 `T_equity/T_buyout`、global base 三种制度 × 三终局、delivery 的 μ 扫描、politics 的 A 路低摩擦），列出 `unified` 值、`phase2` 值、相对差、差异原因（机制合并/口径统一/参数映射）。**不要求强行一致**，但差异必须有解释；
- `report.md`：引擎方程、参数表、与 Phase 2 的映射表、已知简化。

### 阶段 1（并行，全部依赖阶段 0）

**三个主路线 Agent（`p3_route_1/2/3`）**：每个都独立调用统一引擎跑完整 A/B/C/D × low/base/high × 四终局的公共网格（`shared/phase3_common_grid.json`），并各自扩展一个轴：
- `p3_route_1`：`τ×θ` 细网格（步长 .1，含角点），找 `claim_eff` 与可行域的形状；
- `p3_route_2`：`gA × m × 制度` 轴，找全球协调/移动性的临界值；
- `p3_route_3`：`order × H{1,5,10,20,30} × premium{0,.15,.30} × τ_post` 轴，找过渡年限与顺序的可行域。
三个 Agent 在公共网格上的结果必须逐值一致（`grid_gap_max`），这是引擎确定性的交叉检查；报告须列出自己扩展轴的边界/非单调。

**六个约束 Agent（分路核算，每路只回答一道门，但必须用统一引擎）**：
- `p3_capexit`：资本外逃/税基侵蚀——`m`、relocation 弹性、协调覆盖对留存份额、`q_reloc`、`Y` 的敏感曲线；找单边可行所需的最大 `m`。
- `p3_exprop`：征用摩擦/买断可信度——`premium`、补偿可信度、θ 上升速度、无补偿征用的合作成本；找 θ 到 1 的最短可信年限。
- `p3_delivery`：消费地板/交付——五设计 × μ × φ × leak × omit × 时滞；找 `minC_ratio≥1` 的最低交付条件，以及 μ 的临界值。
- `p3_fiscal`：财政债务/通胀——`dCap`、`B_gov0`、利率、铸币税；找债务峰值 ≤ 上限的路径集合与 `B_gov0` 临界。
- `p3_speed`：过渡速度/陷阱——`lag{0,1,2,3}`、phase-in 速度、先加税后修交付；列出全部 trap 类型与触发条件。
- `p3_legit`：合法性/稳定——`stability_index`、`capital_cooperation`、`administrative_capacity` 阈值敏感性；找政治门的最松/最紧阈值下可行集变化。

**路径优化 Agent（`p3_paths`）**：在统一引擎上枚举 `terminal × order × H × τ 路径 × θ 路径 × 校准`，输出：
- 可行路径集合 `feasible_paths.csv`（全部硬门通过）；
- Pareto 前沿 `pareto_frontier.csv`，目标向量（债务峰值、通胀峰值、`minC_ratio` 谷底、`Y_end`、到 θ=1 的年数、治理成本、`Omega_min`）；
- 每档校准的最优候选与"次优但更稳"候选，附完整路径；
- 若可行集为空：绑定门、该门的临界参数、调参能否打开、需要的新机制。

**校准锚点 Agent（`p3_calib`）**：用公开数据给关键参数找经验锚点（资本份额、`K/Y`、`δ`、移动资本份额代理、买断溢价类比、转移项目的到账转化/漏损、债务与通胀上限），写 `calibration_anchors.csv`（参数、锚点值、区间、来源 URL/文献、年份）与建议的 low/base/high。**只提议，不改引擎默认值**；拿不到可靠来源的参数明确标"情景值"。

**反向核对 Agent（`p3_audit`，在其余 Agent 完成后启动）**：
- 用独立脚本从各 Agent 的 `paths.csv` 逐年重算政府预算恒等式、`minC_ratio`、`claim_eff`，核对 `ledger_gap_max`；
- 重跑 `p3_paths` 报告的前 5 条最优路径，确认指标可复现；
- 检查三个主路线 Agent 公共网格一致性；
- 审查是否出现为迎合 `θ=1` 的静默调参（对比 `params.json` 与 `shared/phase3_common_grid.json`）。

---

## 3. 公共网格与校准

- `shared/phase3_common_grid.json`：`gA {.10,.30,.60}` × `calibration {low,base,high}` × `terminal {T_tax,T_equity,T_mixed,T_buyout}` × `route {B,C,D}`；A 路用 Phase 1 基线引擎重跑或引用标注 benchmark。
- 三档校准沿用 Phase 2 的 low/base/high 方向（low 有利于低摩擦，high 高摩擦），参数区间写入 `shared/phase3_params.json`，新增参数一律写来源/理由。
- 任何 Agent 需要改默认参数，只能在自己的 `params.json` 里覆盖，并在报告中列明。

## 4. 统一输出 schema

每个 Agent 输出 `outputs/zoo_rows.csv`，列 = Phase 2 的 31 列 schema + `minC_ratio, minC_floor_pass, claim_eff, equity_base, realization_gap, eval_status, regime_rank_eligible, dual_impl_class(=NA), ledger_gap_max, binding_gate`。另需 `model_grid.csv`（全网格）、`paths.csv`（关键路径时间序列：`year, Y, K, I, C, C_floor, minC_ratio, debt, inflation, theta, tau, claim_eff, Omega, A_avail, B_net, governance, q_admin, q_reloc, q_gov`）、`failures.csv`、`figs/`、`logs/run.log`、`params.json`、`report.md`（逐条回答 §0 三问）、`SHA256SUMS.txt`。

## 5. 禁止事项与验收

1. 不修改 Phase 1/2 任何文件；不改 P4/P3；不推 git；不写论文全文、不投稿。
2. 不把 Phase 1 的 `flight_tau/flight_theta/erosion` 线性乘数作为主模型；不设 `T_dual` 制度。
3. 不为迎合 `θ=1` 调参；失败、不可行、崩溃、负结果必须保留。
4. 阶段 1 的 Agent 只共享 `shared/`（引擎、公共网格、参数、契约）；不读取其他 Agent 的中间结论。
5. 每个 Agent 交付前自查：`zoo_rows.csv` 列名精确；`ledger_gap_max≤1e-8`；`viable`/`phase2_success`/`eval_status` 齐全；失败行保留；`SHA256SUMS.txt` 可校验；`report.md` 逐条回答三问。

## 6. 汇总接口

组织者汇总为：
- `results/Phase3_unified_zoo.csv`、`results/Phase3_feasible_paths.csv`、`results/Phase3_pareto_frontier.csv`、`results/Phase3_constraint_summary.csv`、`results/Phase3_calibration_anchors.csv`；
- `results/Phase3_unified_report.md` + `Phase3_one_page_judgment.md`（逐条回答三问；给出最优路径候选、绑定门、需要的新机制）；
- 反向核对报告 `results/Phase3_audit_report.md`；
- `results/Phase3_phase3_summary_20261223.zip` + `SHA256SUMS.txt`。

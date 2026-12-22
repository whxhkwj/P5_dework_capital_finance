# P5 Phase 2 研究规范：从“q 外生乘数”到“走到 θ=1 的结构机制”

日期：2026-12-23  
工作区：`/home/user/p2_work/P5_work_20261222/phase2_20261223/`  
只读基线：Phase 1 全部文件不改；本规范与 Phase 2 产物全部写在 `phase2_20261223/` 内。

---

## 0. 目标与硬设定

Phase 1 已回答“在给定 q 乘数下账本何时闭合”；Phase 2 要回答：

> **把 θ=1/τ=1、无劳动当成真实制度终局，是否存在一条可执行的买断/税基/资本配置/交付/政治路径走到那里？若不可行，卡在哪一个结构门，需要什么新机制？**

硬设定不变：
- `sCap=0, ES=0, EW=0, trans_share=1`（彻底去工作化）；配给走现金转移/社会分红/负所得税/公共品等交付设计。
- `θ`（公共股权份额）与 `τ^K`（资本收入税率）允许 0→1，含 1 角点；`θ=1` 或等效 100% 公共索取是基准终局，不是装饰。
- 过渡必须显式建模：`θ 0→1` 通过税融资买断/国民财富基金/补偿，不是一夜没收；`τ`、`sCap`、`trans_share`、交付能力均可随时间变化。
- 全部约束开多路核算；保留失败、不可行、崩溃、非单调、参数敏感区、边界；不能只报成功样本。
- 不写论文全文、不投稿、不改 Phase 1 文件、不推 git。

---

## 1. 保留的会计核心与终局定义

### 1.1 会计变量

- `cap_inc_t = max(0, Y_t - w_t·L_t)`；无劳动稳态 `L_t→0 ⇒ cap_inc_t→Y_t`。若模型有资本/土地/数据租金，`cap_inc` 是全部非劳动收入；须在报告中给出 `Y` 与要素分配的闭合。
- 公共索取 `A_t`：Phase 2 由结构模型生成，必须能分解为：
  - 资本收入税 `tax_cap_t`（税基 × 税率 × 征收率）；
  - 公共股权分红 `equity_div_t`（若 θ 是税前利润份额，写 `θ·π_t`；若税后，写 `θ(1−τ)π_t`；**二选一并在模型内说清，不得重复索取**）；
  - 其他（AI levy、买断基金分红、土地/数据租金等）单列。
- `B_net_t = TM_t`（P5 基准；若含 NIT/公共品/行政成本，明确是否进入 B_net 或另设成本）。
- `Ω_t = A_avail_t / B_net_t`；`minC≥Cmin=0.30`；`ledger_gap_max≤1e-8`。
- `phase2_success`：`Ω_min≥1`、`minC≥Cmin`、无 debt/social crash、`ledger_ok`；结构模型可另设 `viable`（含过渡可行性、治理/政治约束），但必须同时报告两个字段。
- 若结构模型有不同会计（如 buyout 债务、通胀、公共投资），必须给出完整预算恒等式与 `ledger_gap_max`，不得隐藏缺口。

### 1.2 终局（每个结构 Agent 都要跑或映射）

| 终局 | 定义 | 关键区别 |
|---|---|---|
| `T_tax` | `τ^K=1, θ=0` | 纯利润税；无股权治理/补偿成本；税基外逃/征管是主风险 |
| `T_equity` | `τ^K=0, θ=1`（或低税） | 纯公共股权/国民财富基金；无税率外逃，但有买断、治理、投资效率风险 |
| `T_mixed` | `τ,θ∈(0,1)`，总索取 `τ+θ(1−τ)≈1` 或按模型定义 | 税+股权组合；须按模型统一口径 |
| `T_buyout` | 通过税融资逐步买断到 `θ=1`，买断后税可降/保持 | 买断成本在过渡期，终局 q 是否改善取决于治理/投资 |
| `T_dual` | `τ=1, θ=1`（仅作 Phase 1 会计极限对照） | 在“税后股权”口径下股权分红=0；不得自动当作推荐终局 |

### 1.3 A/B/C/D 路线

- **A**：Phase 1 诊断路线（外生 κ / P4 兼容），只作需求基准，不作 Phase 2 结构结论。
- **B**：资本收入税为主（`τ^K`，θ=0）。
- **C**：公共股权/税+股权路线（`θ` 或 `τ+θ`）。
- **D**：税融资买断到 `θ=1` 的过渡路线（buyout agent 必跑；其他模型可映射为 `T_buyout`）。
每个结构 Agent 的 `zoo_rows.csv` 必须至少含 A/B/C 三路对照（B/C 可以用自己模型的对应制度；A 可用 Phase 1 基线引擎重跑或引用明确标注的 benchmark，不能省略）。

---

## 2. 五个结构模型最小要求

### 2.1 Agent 1：内生 AI 资本、投资与税基（`p2_capital`）

**要替代的 Phase 1 假设**：`g_eff` 外生、`q` 外生乘数、`cap_inc` 残差。

最小方程（可扩展，但必须写清）：

1. 资本存量：`K_{t+1}=(1−δ)K_t+I_t`；区分：
   - 移动 AI 资本 `K^M`（模型/软件/IP/可迁移算力设备），可 relocation；
   - 不可移动 AI 基础设施 `K^F`（数据中心、能源、土地、频谱、本地数据），折旧慢、难退出；
   - 可选：`D_t` 数据/频谱/土地固定因子。
2. 产出：`Y_t = Z_t (K^M_t)^{α_M}(K^F_t)^{α_F} D^{α_D}`（或 AK 形式；α 和为 1 或规模报酬；无劳动稳态下 `L` 份额→0，`cap_inc→Y`）；须报告 `Y`、`K`、`I`、`cap_inc` 路径。
3. 投资：`I_t = s(π^K_t)·Y_t` 或 q 理论 `I_t = κ_I (q_t−1)K_t + δK_t`；`π^K_t` 为税后/股权后净回报；`τ、θ` 通过净回报影响投资。
4. 税基/征收：`tax_base_t = cap_inc_t`（或模型内利润税基）；征收率 `q_t = q_admin × q_relocation × q_governance`（分项，不合成一个黑盒）；relocation 由移动资本份额、国内外净回报差、调整成本决定，不使用 Phase 1 线性 `flight`。
5. 政府预算：`A_t = tax_cap_t + equity_div_t`；买断不在本模型主跑（由 Agent 2 做），但 `θ` 作为利润份额会改变投资回报；`θ=1,τ=1` 的“税后股权”重复定义须按 §1.1 处理。
6. 必须输出：`K_end/GDP, I_end/GDP, Y_end_index, tax_base/GDP, q_effective, Ω_min, minC, A_end/GDP, C 路径`；至少跑 τ/θ 0→1 的角点与 {0,.25,.5,.75,1} 网格。
7. 校准区间：`δ` .04–.10；`α_M/α_F` 情景；资本调整成本/移动弹性 0–2；折旧/回报率用区间，不假装精确估计。至少低/中/高三档。

### 2.2 Agent 2：公共所有权/买断过渡（`p2_buyout`）

**要替代的 Phase 1 假设**：`theta_max` 硬 clamp、`gov_loss` 固定乘数、`θ=1` 一夜可达。

最小方程：

1. 公共财富基金 `F_t`；公共股权份额 `θ_t`；买断价 `P_t = (1+premium_t)·(θ_t−θ_{t−1})·V_t`（`V_t` 为股权价值，可用 K 或市值/GDP 定义）；补偿可用现金/债券/基金份额。
2. 资金来源：`tax_cap_t + equity_div_t + 债务 + 通胀/铸币税（可选）`；债务动态、利息、上限；不得把买断支出隐藏在预算外。
3. 治理/公共投资：`gov_loss(θ)` 或公共基金管理费/效率损失；公共投资是否替代私人投资（挤出/挤入）作为情景。
4. 买断顺序与制度：
   - 税为主先积累基金再买断（tax-first）；
   - 股权为主（自有股权滚存/国民财富基金）；
   - 混合；
   - 补偿式 buyout（溢价/债券/现金）；
   - 无偿征用（expropriation，作为对照，不默认）；
   - 买断后 `τ` 降为 0 或保持低税率。
5. 必须回答：`θ=1` 能否通过可信买断达到？买断后 `q` 问题是否消失，还是把成本挪到过渡期（税/债/通胀）？买断的最短/最稳年限、债务峰值、消费谷底、治理成本。
6. 至少跑：buyout horizon {1,5,10,20,30}；premium {0,.15,.30}；tax-first/buyout-first/mixed；`θ` 目标 {.5,1}；`gA` {.10,.30,.60}；与 B/C 基线对照。

### 2.3 Agent 3：资本流动/全球约束（`p2_global`）

**要替代的 Phase 1 假设**：单国 `flight_tau/flight_theta` 线性乘数；无协调。

最小模型：

1. 两地区或小开放经济：本国 + 外国；资本可移动比例 `m`（`0–1`）与不可移动比例 `1−m`（AI 算力/能源/数据/基础设施）；`m` 由情景区间给出（如 .3/.5/.7/.9），不预设“全部可逃”。
2. 资本配置：净回报差 `r_net`（税/股权/风险溢价/public governance）；relocation 份额由 logit/二次调整成本决定；区分：
   - unilateral（单边开放，无协调）；
   - coordination（全球最低税/AI 算力登记/信息交换/国际协议）；
   - fragmented（有限/区域协调，覆盖部分资本）；
   - capital control（单边资本管制，效率损失/影子折扣）。
3. 税基：`Y`、`K`、`tax_base`、`q_effective` 由配置内生；不能直接乘 `flight`。
4. 必须回答：完全流动+无协调下 `θ=1` 是否不可行？需要什么全球制度（最低税、AI 算力/能源登记、数据税、协调征税）？若 AI 资本高度不可移动，`θ=1` 的可行域如何变化？明确不预设全球协调必然存在。
5. 至少跑：`m` {.3,.6,.8}；制度 {unilateral, coordination, fragmented, capital_control}；`τ/θ` 各 0→1；`gA` {.10,.30,.60}；输出资本留在本国的比例、税基、GDP、Ω、minC、福利/消费。

### 2.4 Agent 4：交付/社会分红（`p2_delivery`）

**要替代的 Phase 1 假设**：`μ_TM` 固定、`φ` 规则、`universal` 仅按 `univ_rate` 且早期无桥接、漏损只降消费。

比较至少四种交付设计：
- `existing`（P4 φ 规则）；
- `universal social dividend`（全民 flat，含不同 `univ_rate` 与分阶段/桥接）；
- `negative income tax / guaranteed income`（保证额 G + taper，自动稳定器）；
- `public goods / in-kind`（公共品/实物配给，`μ` 与行政成本不同）；
- 可选：`universal` + 公共品组合。

模型要求：
- 交付技术：`μ_design`、行政/漏损成本、覆盖率/申领率、支付时滞；`μ=.3/.5/.8`，leak 0/.1/.2，omit 0/.05/.2 分档；不是只改参数名字，要写清账单/消费转化/覆盖三条链。
- 重点解决：`μ_TM<.5`、`φ<.65`、漏损、`universal` 在 B/C 早期 Ω<1、`gA=.10` 仍卡消费地板。
- 找低 `gA`/低财政能力下维持 `minC≥.30` 的最低条件；失败/负结果全部保留。
- 至少跑：design × `μ` × `φ` × leak × omit × `gA` {.10,.30,.60} × 融资强度 {low, mid, high}；输出 `minC, Ω_min, coverage, administrative_cost, debt`。
- 与 A/B/C 基线融资对照（B/C 的税/股权融资由 Phase1 或简单接入）。

### 2.5 Agent 5：过渡/政治经济/稳定（`p2_politics`）

**要替代的 Phase 1 假设**：线性 phase-in、无政策时滞、无合法性/补偿可信度。

模型要求：
- 路径顺序：`tax→buyout` vs `buyout→tax`；`先修交付` vs `先加税`；shock vs 5/10/20 年 phase-in。
- 状态变量：`sCap_t, trans_share_t, τ_t, θ_t, 交付能力 μ_t/φ_t`、债务/利息、征收能力、政策时滞（观测/立法/实施 1–3 年）、补偿可信度、社会稳定/合法性指标。
- 政治可行性可计算约束（示例，需明确定义与阈值敏感性）：
  - `compensation_credibility_t`（买断补偿兑现率/债券可信度）；
  - `stability_index_t`（消费/覆盖率/失业压力/政治支持的加权，需给出公式）；
  - `capital_cooperation_t`（资本所有者接受度/投资不低于某阈值）；
  - `administrative_capacity_t`（征管能力）。
- 找“到 1 的最短安全路径”和“看似慢但更稳的路径”；报告最差陷阱（长过渡/先加税后修交付/补偿不信任/债务峰值）。
- 至少跑：order {tax-first, delivery-first, buyout-first, mixed}；speed {1,5,10,20}；lag {0,1,2}；gA {.145,.30,.60}；`μ` {.3,.5,.8}；输出路径指标与 viability。
- 不能写成口号；所有政治约束必须是公式/阈值/情景。

---

## 3. 共享对照与校准

### 3.1 校准原则

- Phase 1 参数保留作对照；Phase 2 新增参数一律写来源/理由/区间，不假装精确估计：
  - 折旧 `δ`：.04–.10；资本调整成本/移动弹性：0–2；移动资本份额 `m`：.3–.9；
  - 买断溢价：0–.30；治理损失：0–.30；公共投资效率：.5–1.0；
  - 交付 `μ`：.3–.8；leak：0–.2；omit：0–.2；政策时滞：0–3 年；
  - 政治可行性阈值：明确公式，做 ±敏感性。
- 每个 Agent 至少三档：`low`（有利于私人资本/低治理成本）/`base`/`high`（高摩擦），不得只跑最有利档。

### 3.2 必须回答的硬问题映射

| 硬问题 | 主要负责 Agent | 其他 Agent 必须提供 |
|---|---|---|
| 无劳动稳态 `A_end/GDP=1` 是否仍闭合；四种终局消费/投资/治理/合法性 | capital, buyout | global/delivery/politics 给出对应终局行 |
| Phase1“θ=1 同时 τ=1 最脆”是制度还是乘数假象 | buyout, global | capital 给出联合暴露；politics 给出可信度/合法性 |
| 若 θ=1 仍不可行，卡在哪、需要什么新机制 | global, buyout, capital | delivery/politics 给出交付/政治门 |
| 若 θ=1 可行，给时间表/政策序列与代价 | buyout, politics | 其他 Agent 提供自己分支的代价列 |
| 完整失败/边界/非单调 | 全部 | `failures.csv` 保留 |

---

## 4. 统一输出 schema（`zoo_rows.csv`，每 Agent 必须生成）

路径：`agents/<agent>/outputs/zoo_rows.csv`。列名固定如下（缺失填 `NA`，不得改列名）：

```
agent, model, scenario, calibration, route, terminal, policy_order, gA,
tau_K, theta, buyout_year, T,
viable, phase2_success, Omega_min, minC,
A_end_over_GDP, K_end_over_GDP, I_end_over_GDP, Y_end_index,
C_min_over_Cmin, debt_end_over_GDP, inflation_max, governance_cost,
q_effective, tax_base_over_GDP, coverage_end, legitimacy_pass,
ledger_gap_max, binding_gate, notes
```

字段约定：
- `route` ∈ `A/B/C/D`；`terminal` ∈ `T_tax/T_equity/T_mixed/T_buyout/T_dual/NA`；
- `viable`：结构模型综合可行（含过渡/政治/合法性）；`phase2_success`：P5 会计判据（若模型改变会计，填模型内等价并解释）；
- `Y_end_index`：相对同模型无税/无θ 基准的期末产出指数（基准=1）；`Y_end` 原值放 `model_grid.csv`；
- `q_effective`：`A_t / [(τ+θ(1−τ))·cap_inc]`（分母>0 时）；不适用填 `NA`，并在报告解释；
- `governance_cost`：占 GDP 或股权分红比例自定，须在 `params.json` 说明单位；
- `ledger_gap_max`：模型财政闭合缺口最大值；所有主表必须 ≤1e-8（或说明为何为模型外会计）。
- 另需 `outputs/model_grid.csv`（全网格，含所有列）、`outputs/paths.csv`（关键路径时间序列：`model, scenario, route, terminal, policy_order, year, Y, K, I, C, minC, debt, inflation, theta, tau, Omega, governance` 等）、`outputs/failures.csv`、`figs/*.png`、`logs/run.log`、`params.json`、`report.md`、`SHA256SUMS.txt`。

---

## 5. 禁止事项与验收

1. 不修改 Phase 1 的 `P5_model_spec.md`、`engine/`、`agents/`、`results/P5_panorama/`；不改 P4/P3；不推 git；不写论文全文、不投稿。
2. 不把 Phase 1 的 `flight_tau/flight_theta/erosion` 作为 Phase 2 主模型；只能作对照/上界。
3. 不为了迎合 `θ=1` 调参；失败、不可行、崩溃、负结果必须保留。
4. 每个 Agent 独立目录、独立引擎/脚本；禁止读取其他 Agent 的中间结论；只共享本 spec/审计/Phase 1 冻结结果。
5. 每个 Agent 交付前自查：`zoo_rows.csv` 存在且列名精确；所有 `ledger_gap_max≤1e-8`（或说明）；`phase2_success`/`viable` 都有；失败行保留；`SHA256SUMS.txt` 可校验；`report.md` 回答 §3.2 中与自己相关的问题。

---

## 6. 汇总接口

组织者统一汇总为：
- `results/Phase2_model_zoo_summary.csv`：五个结构的 `zoo_rows.csv` 合并 + 同口径比较；
- `results/Phase2_model_zoo_report.md` + `Phase2_one_page_judgment.md`；
- 失败/边界/敏感性附录，保留所有原始 CSV/图/日志路径；
- 若需要扩展模型（如新增全球协调机制、公共投资效率内生），先写 `Phase2_extension_notes.md`，不得静默改参数。
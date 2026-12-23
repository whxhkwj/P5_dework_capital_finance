# P5 Phase 2 综合报告：把 `θ=1` 当制度来算

日期：2026-12-23  
隔离根目录：`/home/user/p2_work/P5_work_20261222/phase2_20261223/`  
输入：`P5_phase2_spec.md`、`P5_phase1_audit.md`、`shared/phase2_contract.md`、五个结构 Agent 的 `outputs/`、`report.md`、`params.json`、`logs/run.log`。  
范围：只做结构模型比较与综合判断；不改 Phase 1/P4/P3，不写论文全文，不投稿，不推 git。

**canonical 修订（2026-12-23）：** 本版在原始 Agent 输出之上加统一评价层（`results/canonical/`）。消费地板统一为 `minC_ratio = min_t C_t/C_floor`，公共索取统一为 `claim_eff = 1-(1-τ_K)(1-θ)`，`T_dual` 改标 `T_public_full`、只作会计极限、不进制度排名。各节表格里的 `minC/Cmin` 列即 `minC_ratio`；原始口径差异见 §1.3。

---

## 0. 结论摘要

0. **统一口径后的终局状态：** 56 个终局行中 `feasible_structural 4`（buyout low `T_equity`、buyout low `T_buyout`、capital high `T_mixed`，加 1 行 `T_public_full` 不排名）、`accounting_only 10`、`infeasible 42`。全网格 4,234 行中 `minC_ratio≥1` 的 1,545 行；按 Agent 的地板通过率 delivery 14.4%、politics 0%（16 行代表集）、global 32.2%、buyout 40.6%、capital 47.1%。**消费地板是比 Ω 更紧的门。**

1. **五路结构模型全部跑通，账本闭合。** 五个 Agent 的 `zoo_rows.csv` 共 4,234 行，31 列 schema 逐列一致；全网格分别为 capital 234、buyout 2,199、global 3,600、delivery 23,085、politics 6,480 行。所有主表 `ledger_gap_max ≤ 7.22e-16`，无手工删失败行。
2. **`A_end/GDP=1` 不是账本闭合条件，而是“完全捕获 + 无治理损耗 + 无外迁”的会计极限。** 无劳动稳态下资本收入=GDP；若 `q=1`，`τ=1,θ=0` 或 `θ=1,τ=0` 都给出 `A=GDP`。但结构模型中 `A_end/GDP` 仅 0.3–0.9，这是税基、外迁、治理、公共投资的捕获损失，**不是账本漏记**；五个模型的预算恒等式都闭合。
3. **Phase 1 的“`θ=1` 同时 `τ=1` 最脆”主要是设定产物，不是制度真命题。** Phase 1 把 `flight_tau` 与 `flight_theta` 相加进同一个 `q`，在 `τ=θ=1` 时 combined flight 仅 `.075`，把 `q` 压到 `.058`。Phase 2 的资本/全球模型让两种工具通过同一净回报—投资—relocation 模块作用，不再复现“双重打满额外崩塌”；`T_dual` 在税后股权口径下 `equity_div=θ(1−τ)qπ=0`，不是独立终局。
4. **但 `θ=1` 不是自动可行。** 在当前结构摩擦区间内，`θ=1` 只在**低摩擦 + 高交付转化率 + 可信慢买断 + 协调/管制**的组合下成立；base/high 摩擦下不可行。卡点不是单一 `q`，而是六道门：全球协调/资本流动、过渡债务/补偿、交付转化 `μ`、治理/公共投资效率、政治合法性/可信度、税基定义与征管。
5. **四条终局没有一条在所有模型里占优。** `T_tax` 公共流入较高但投资/资本存量坍缩、消费地板常破；`T_equity` 投资与产出较稳但治理损耗和资本外流更大；`T_mixed` 相对稳但 base 下常贴消费地板；`T_buyout` 把成本显式挪到过渡期，低摩擦可行、base/high 债务陷阱。**没有“按一个按钮到 1”的制度。**
6. **可行时间表只在低摩擦下有。** 5 年 buyout-first：债务峰值/GDP 约 .896、通胀峰值 .139、`minC=.300`；10 年 mixed：债务 .643、通胀 .113、`minC=.300`；20 年 mixed：债务 .520、通胀 .069、`minC=.303`；20 年 tax-first：债务 .701、`minC=.357`。这些都是**下界成本**，不是 base/high 的可行承诺。
7. **完整失败点保留。** 失败、角点、非单调、债务护栏、通胀上限都在各 Agent 的 `outputs/failures.csv`、`model_grid.csv`、`paths.csv`，本报告不删失败路线，不为了迎合 `θ=1` 调参。

---

## 1. Phase 1 结构审计与 Phase 2 统一口径

### 1.1 哪些是 reduced-form，哪些是模型内硬结果

完整清单见 `P5_phase1_audit.md`。核心结论：

| 类别 | 内容 | 处理 |
|---|---|---|
| reduced-form（假设） | `flight_tau`、`flight_theta` 线性相加；`erosion` 随自动化比例线性；`gov_loss` 固定乘数；`eta_theta` 线性增长拖累；`theta_max` 硬截断；`μ`、`φ`、`leakage`、`omit` 政策参数 | Phase 2 不作为主模型；只作 Phase 1 对照/最坏情景上界 |
| 模型内硬结果 | 无劳动稳态 `cap_inc=Y`；`q=1` 时 `τ=1` 或 `θ=1` 的 `A=Y` 会计恒等式；`τ=1` 时税后股权分红=0；`B_gov0>dCap` 债务门；`Ω=A_avail/B_net`；`τ` 不能提高 `μ` | 保留为会计/定义约束；不当作行为结果 |
| 假设产物 | 两个 flight 同时线性相加；`theta_max=.25`；`universal` 无 phase-in/桥接；`μ` 固定；无投资方程的 `g_eff` 线性拖累 | Phase 2 分别拆开重做；不得静默复用 |
| 可能是真约束 | 移动 vs 不可移动 AI 资本；全球协调缺失/碎片化；公共投资/治理效率；买断补偿与过渡债务；交付行政能力；政治合法性；税基定义/征管时滞 | 五个结构 Agent 的主对象；本报告逐项报告 |

### 1.2 五个终局定义

| 终局 | 设定 | `claim_eff` | 会计/制度含义 |
|---|---|---:|---|
| `T_tax` | `τ=1, θ=0` | 1 | 100% 资本利润税；无股权治理/补偿成本 |
| `T_equity` | `τ=0, θ=1`（或低 τ） | 1 | 100% 公共股权/国民财富基金；有治理与公共投资效率问题 |
| `T_mixed` | `τ∈(0,1), θ∈(0,1)` | `τ+θ(1−τ)` | 税+股权组合；本报告取 `τ=.5,θ=.5`（.75）或 buyout 的 `.35/.50`（.675） |
| `T_buyout` | 路径买断到 `θ=1`，买断后 `τ` 可低 | →1 | 成本在过渡期：补偿、债务、通胀、治理 |
| `T_public_full`（原 `T_dual`） | `τ=1, θ=1` | 1（**不是 2**） | **仅会计极限**：税后股权口径下 `equity_div=θ(1−τ)qπ=0`，不构成独立制度；`regime_rank_eligible=False` |

**关键口径：** 所有模型都口头采用“`θ` 是税后利润的公共股权份额”（`equity_base=after_tax`），因此 `τ=1` 时股权分红为 0，`T_public_full` 不应被理解为“对同一笔利润拿两次”。若把 `θ` 改成“税前利润份额”，就必须改公式为 `θ·q·π`，不能再叠加 `τ·q·π`，否则是重复索取。两种口径下公共索取的并集都是 `claim_eff = 1-(1-τ)(1-θ)`。

### 1.3 跨模型可比性说明（必须显式看）

1. **`minC` 口径不完全一致，统一列是 `minC_ratio`。** `p2_capital`、`p2_buyout` 的 `minC` 是消费/GDP 水平（地板 `.30`）；`p2_global`、`p2_delivery`、`p2_politics` 的 `minC` 实际是 `C/Cmin` 比率（`C_min_over_Cmin` 列）。canonical 层把两者统一成 `minC_ratio = min_t C_t/C_floor`（`minC_ratio_source` 记录来源；原始值保留为 `minC_raw`），`minC_floor_pass = minC_ratio≥1`。**不要直接拿两列原始 `minC` 比大小。**
2. **`A_end/GDP` 口径不完全一致。** capital 的 `A_end` 是资本收入征收额（再扣公共投资后才是 `A_avail`）；buyout 的 `A_end` 是公共毛收入；global 的 `A` 是留存产出上的公共收入；delivery 的 `A_engine` 是外生财政路径。它们都不能直接当“可分配净收入”。本报告只在**同一模型内**比较 `A_end/GDP`。
3. **`viable` 与 `phase2_success` 不是一回事。** `phase2_success` 主要是 `Ω≥1`、`minC` 不破、账本闭合；`viable` 还叠加结构/政治门（资本流动、治理、债务、合法性、补偿可信度）。例如 capital base 的 `T_equity` `phase2_success=True` 但 `viable=False`（capital_flow 门）。本报告以 `viable` 为主判据，`phase2_success` 作会计层对照。
4. **`T_dual` 实现存在模型间差异，canonical 层已显式分类。** `Phase2_T_dual_audit.csv`（11 行）用同模型、同校准的 `T_tax`/`T_equity` 最近邻判定：capital（low/base/high）与 global（三种制度）为 `tax_equivalent`；buyout（三档）为 `equity_equivalent`；politics base 为 `equity_equivalent`、low 为 `tax_equivalent`。**因此 `T_dual` 只作会计极限检查（`T_public_full`），不进入制度排名；源模型的一致化留给 Phase 3 统一引擎。**
5. **`p2_politics` 的路径水平值不可与其它模型直接比。** 其 `Y` 路径按 `gA` 复利到数千，属模型内相对指数；该 Agent 的结论只用于政治门/顺序/时滞排序，不用于绝对产出比较。
6. **`p2_capital` 的消费门有“权益固定 `.30`”的设定成分。** 该模型 `TM_ent=.30`、`μ=.50`，所以即使 `Ω>4`，转移上限也只有 `.15` 消费，`T_tax` 必然 `minC=.15`。这应归为“待遇上限假设 + 交付转化”，不能单独读成“税融资不足”。真正资源不足要看 `Ω` 与 `A_avail`；消费是否够要看 `μ` 与待遇规则（见 `p2_delivery`）。

---

## 2. 五路模型总览

| Agent / 模型 | 全网格 n | viable | phase2_success | 主导绑定门（全网格） | 主要回答 |
|---|---:|---:|---:|---|---|
| `p2_capital` / `endogenous_capital_v1` | 234 | 44 | 72 | consumption 74、capital_flow 63、governance 28 | 内生资本、投资、税基、q 三分项 |
| `p2_buyout` / `buyout_v1` | 2,199 | 162 | 352 | debt/debt_trap、consumption、buyout_incomplete、inflation | 买断顺序、年限、补偿、债务、通胀、治理 |
| `p2_global` / `soe_two_region_v1` | 3,600 | 363 | 355 | consumption_floor 1,888、debt 792、capital_hollowing 413、fiscal_gap 8 | 单边/协调/碎片化/管制；移动 vs 不可移动 |
| `p2_delivery` / 5 种交付设计 | 23,085 | 2,573 | 2,573 | omega 11,295、econ 9,217 | universal/existing/NIT/公共品/combo；`μ/φ/leak/omit/bridge` |
| `p2_politics` / `politics_transition_v1` | 6,480 | 144 | 254 | Omega 3,463、minC 2,763、social 110 | 顺序、5/10/20 年、时滞、AC/CC/KC/SI 政治门 |

校准仍为三档情景（low/base/high），不是经验点估计。各 Agent 的参数区间和理由在各自 `params.json`、`report.md`；本报告不假装精确估计。

---

## 3. 硬问题一：无劳动稳态下 `A_end/GDP=1` 是否仍账本闭合？

**答：作为会计恒等式，在完全捕获下成立；作为结构结果，不成立；但账本仍然闭合。**

- 无劳动稳态：劳动份额→0，`cap_inc=Y`。
- `T_tax, τ=1, θ=0, q=1`：`A=tax_cap=qY=Y`，所以 `A_end/GDP=1`。
- `T_equity, τ=0, θ=1, q=1`：`A=equity_div=qY=Y`，同样 `=1`。
- 一旦 `q=q_admin·q_reloc·q_gov<1`，或公共投资/治理成本从 `A` 中扣除，`A_end/GDP` 就小于 1：
  - capital base `gA=.30`：`T_tax .713`、`T_equity .570`、`T_mixed .673`、`T_buyout .606`、`T_dual .713`；
  - buyout low：`T_tax .775`、`T_equity .786`、`T_mixed .533`、低摩擦买断可行中位 `.79–.81`；
  - global base `m=.60`：单边 `T_equity .525`，协调 `.709`，管制 `.729`；`T_tax` 协调 `.834`。
- 这些缺口来自 `q_admin`、`q_reloc`、`q_gov`、公共再投资/治理成本，**不是账本残差**。五个 Agent 的 `ledger_gap_max` 分别为 0、7.22e-16、0、0、0，均 ≤1e-8。
- 因此报告里应把 `A_end/GDP=1` 写成“无摩擦完全捕获极限”，不能写成“账本闭合条件”。真正的账本闭合是：`R + ΔB + M + cash_draw = demand + P − fund_issue + G + I_pub`（buyout）或 `spend=A+deficit`（global/politics）等，逐年残差为零。

**结论：** 如果有一天 `q→1` 且没有治理损耗/公共投资扣减，`A_end/GDP=1` 会回来；但结构模型告诉我们，单边把 `τ` 或 `θ` 打到 1 会同时压低投资、抬高外迁、放大治理损失，闭合条件并不自动满足。

---

## 4. 硬问题二：四种/五种终局的消费、投资、治理、合法性

### 4.1 资本/投资/税基模型（`p2_capital`，base, `gA=.30`）

| 终局 | τ/θ | Ω_min | minC/Cmin | A/GDP | K/Y | I/Y | Y_end_index | q_eff | 治理成本/GDP | 首门 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `T_tax` | 1/0 | 2.94 | .50 | .713 | .849 | .059 | .047 | .713 | 0 | capital_flow |
| `T_equity` | 0/1 | 1.43 | 1.24 | .570 | .849 | .059 | .047 | .570 | .114 | capital_flow |
| `T_mixed` | .5/.5 | 2.26 | .92 | .673 | 2.239 | .313 | .516 | .897 | .021 | consumption |
| `T_buyout` | .25/1 | 1.28 | 1.85 | .606 | 1.144 | .080 | .094 | .606 | .086 | capital_flow |
| `T_dual` | 1/1 | 2.49 | .65 | .713 | .849 | .059 | .047 | .713 | 0 | capital_flow |

读法：
- `T_tax` 和 `T_equity` 把私人净回报压到接近零，投资掉到维持性折旧水平（`I/Y .059`），GDP 指数掉到 `.047`，资本存量 `K/Y .849`；`T_tax` 的 `Ω` 高只是因为在极低产出上仍按比例征税，不能当作“可持续高福利”。
- `T_equity` 比 `T_tax` 多治理成本（`.114/GDP`）和治理折价（q .570 vs .713），但消费略高（`minC .373` vs `.150`，因资本税后仍有部分留存/分配路径不同）。两者在 base 都被 `capital_flow` 绑定。
- `T_mixed (.5,.5)` 资本存量 `K/Y 2.24`、投资 `.313`、产出 `.516`；但 `minC .276` 差一点破地板——瓶颈是交付，不是资本。
- `T_buyout` 映射（10 年税融资 ramp）在 base `minC .556`、`Ω 1.28`，但 `capital_flow`/治理门使 `viable=False`；`phase2_success=True` 只说明会计层可过。

### 4.2 买断模型（`p2_buyout`，稳态终局，`gA=.30`）

| 校准 | 终局 | Ω_min | minC/Cmin | A/GDP | K/Y | Y_end_index | 债务期末/GDP | 治理成本/GDP | q_eff | viable |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| low | `T_tax` | 1.49 | 1.02 | .775 | 1.115 | .479 | 0 | .016 | .805 | False* |
| low | `T_equity` | 2.38 | 1.02 | .786 | 2.599 | .756 | 0 | .042 | .805 | True |
| low | `T_mixed(.35/.5)` | 1.67 | 1.02 | .533 | 2.778 | .784 | 0 | .025 | .809 | False* |
| low | `T_dual` | 2.38 | 1.02 | .786 | 2.599 | .756 | 0 | .042 | .805 | True |
| base | `T_tax` | 1.03 | .48 | .528 | .553 | .415 | 50 | .016 | .558 | False |
| base | `T_equity` | 1.23 | .53 | .481 | 1.155 | .617 | 50 | .038 | .499 | False |
| base | `T_mixed` | 1.16 | .45 | .354 | 1.256 | .645 | 50 | .023 | .544 | False |
| high | `T_equity` | 1.23 | .18 | .266 | .496 | .486 | 50 | .026 | .282 | False |

\* low `T_tax`/`T_mixed` 的 `viable=False` 是 `buyout_incomplete` 标记（常数终局没有买断路径，却被该标记命中），属于实现口径问题；应看 `phase2_success` 与 `binding_gate`。本表不拿这个 `viable` 做制度排序。

读法：
- low 档 `T_equity` 和 `T_buyout` 可行，`A/GDP≈.79`，`K/Y≈2.6`，`Y_end≈.76`；`T_tax` 的 `K/Y` 只有 `1.12`，`Y_end .479`——纯税在低摩擦下仍把资本压得更低。
- base/high 所有稳态终局债务走到 50×GDP 护栏，说明**不是买断动作本身**，而是买断后公共收入不足以覆盖账单/治理/公共投资，进入债务螺旋。
- `T_mixed` 的 `A/GDP` 最低（.53 low，.35 base），但 `Y_end` 和 `K/Y` 不差；税+股权组合把收入做小但保留更多私人投资，属于“低公共收入、较高私人投资”的混合。

### 4.3 全球模型（`p2_global`，base, `gA=.30`, `m=.60`）

| 制度 | 终局 | Ω_min | minC/Cmin | A/GDP | K/Y | 留存份额 | q_eff | 首门 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| unilateral | `T_tax` | 1.53 | .699 | .640 | .325 | .195 | .950 | capital_hollowing |
| unilateral | `T_equity` | 1.25 | .699 | .525 | .268 | .147 | .808 | capital_hollowing |
| coordination | `T_tax` | 1.99 | .699 | .834 | .423 | .565 | 1.000 | consumption_floor |
| coordination | `T_equity` | 1.69 | .699 | .709 | .360 | .565 | .850 | consumption_floor |
| coordination | `T_mixed(.5/.5)` | 1.45 | .977 | .610 | .436 | .565 | .975 | consumption_floor |
| capital_control | `T_equity` | 1.74 | .699 | .729 | .370 | .950 | .808 | consumption_floor |

读法：
- 单边下 `T_equity` 留存只剩 .147，`A/GDP .525`，`capital_hollowing`；这就是“税基空心化”主门。
- 协调把留存拉到 .565，`Ω` 升到 1.69–1.99；但 `μ=.5` 时 `minC/Cmin=.699`，仍破消费地板。**全球制度解决第一道门，不解决第二道门。**
- 管制把留存截到 .95，`Ω 1.74–2.05`，但有效率损失/影子折扣；消费地板同样破。管制是防御性工具，不是协调的等价替代。
- `m=.60` 已如此；`m=.9` 单边 `T_equity` `Ω=.520`、留存 `.014`，更紧。

### 4.4 终局综合判断（同口径读表）

| 终局 | 消费 | 投资/资本 | 治理 | 合法性/政治可行性 | 综合 |
|---|---|---|---|---|---|
| `T_tax` | 依赖交付；capital 的 `minC .15` 受 `TM_ent=.30` 设定拖累；buyout low `.305` 可过，base `.143` 破 | 最差：`K/Y .85–1.12`、`I/Y .04–.06`、`Y_end .05–.48` | 无股权治理成本，但税基完全系于征管 | politics base KC 最低（保留份额→0）、B/C/D 无 viable；低摩擦仅 A | **高公共流入、低资本留存**；不是自动“最稳” |
| `T_equity` | low `minC .305–.373` 可过；base `.159` 破；需 μ≥.8 | 比 T_tax 好：buyout low `K/Y 2.6`、`Y_end .756`；capital base `K .849` 因资本外流 | 治理成本 `.04–.12/GDP`，q_gov 折价 | CC/KC 过渡期绑定；买断可信度是关键 | **有条件可行**：高治理效率+高 μ+低移动性/协调 |
| `T_mixed` | 常贴地板：capital base `.276`、buyout base `.134`；low `.305`；global `.977` 但资本 `μ=.5` | 资本保留最好：`K/Y 2.2–2.8`、`I/Y .26–.37`、`Y_end .52–.78` | 中低；`T_mixed` 税+股权总索取较高时治理成本上升 | 压力分摊，政治可行性优于两个角点 | **最像“可谈判的中间态”**，不是终局 1 |
| `T_buyout` | low 可行 `minC .300–.357`；base/high 破 | low `K/Y 2.6–2.9`、`Y .76–.81`；base/high 债务陷阱 | 过渡期治理成本 `.04/GDP` | 依赖补偿可信度、债务上限、时滞；politics 高摩擦下买断-first 触发 CC/KC 下杀 | **只在低摩擦可行**；成本显式跨期，不消除 q |
| `T_dual` | 会计极限：`equity_div=0`；数值或等同 `T_tax` 或 `T_equity` 扣治理 | 随实现不同 | 随实现不同 | 不是制度安排 | **剔除出制度排名**，只作 Phase1 对照 |

---

## 5. 硬问题三：`θ=1` 同时 `τ=1` 最脆，是制度真命题还是设定假象？

**答：主要是 Phase 1 的设定假象；结构模型不复现“双重打满额外崩塌”，但各自渠道的真成本仍在。**

### 5.1 Phase 1 的算术来源

Phase 1 S1 mild（`τ=1,θ=1`）：
- `erosion` 因子 `.767`；
- `flight_tau` 因子 `.575`；
- `flight_theta` 因子 `.500`；
- combined flight = `.575 + .500` 后与 `1` 的差 `.075`（加法结构），`q_end=.058`，`Ω=.280`，`A/GDP=.056`。
- 这里 `flight_tau` 与 `flight_theta` 不是两个独立物理机制，而是把两个线性惩罚塞进同一括号；`θ=1` 和 `τ=1` 同时出现时被加总，当然会“最脆”。

### 5.2 结构模型的反证

- `p2_capital` base `gA=.30`：`T_dual` 与 `T_tax` 的 `q_eff=.7125`、`K/Y=.849`、`I/Y=.059`、`A/GDP=.7125` **完全同值**；`T_dual` 的 `minC=.196` 略高于 `T_tax .150`，但低于 `T_equity .373`。没有“复合外逃”额外崩塌。
- `p2_global` base `m=.60`，协调：`T_dual Ω=1.980`、`T_tax Ω=1.989`，几乎相同；`T_equity 1.691`。单边：`T_dual 1.510`、`T_tax 1.526`。没有 `T_dual` 比两者都低一个数量级。
- `p2_buyout` low：`T_dual` 数值约等于 `T_equity`（`A .786`、`K/Y 2.60`、`q .805`），不是 `T_tax`；这是该模型在 `θ=1` 时仍把公共投资/治理路径算进去的结果，仍不是“双重索取”。
- Phase 1 的 `q=.058` 在结构模型里没有对应物；结构模型中最低的 `q` 是 capital high `T_equity .321`、`T_equity` base `.570`，仍远高于 `.058`，且可由 `q_reloc/q_gov` 分解解释。

### 5.3 加入买断、补偿、公共投资、管制/协调后，结论怎么变？

| 机制 | 对 `θ=1` 的影响 | 证据 |
|---|---|---|
| 买断/补偿 | 不消除 q；把成本变成过渡期债务/通胀/治理。低摩擦可买断；base/high 债务陷阱 | buyout low 154/720 viable；base/high 0/720；D 可行中位债务峰值 .39–.62，fast H5 .896、通胀 .139 |
| 补偿可信度 | 提高政治可行性，但依赖债务/兑现；不可信则 CC/KC 下杀 | politics `trap_credit`：CC 递归下杀、KC 随之下滑；`CC≥.65` 门 |
| 公共投资 | 可维持 `K/Y` 和产出，但取决于 `eff_pub/crowd`；base/high 公共投资效率不足 | buyout low `eff_pub=1.0, crowd=+.15` 才可行；global `T_equity` base `K/Y .36` vs low .? |
| 资本管制 | 截住留存（.95），但有效率损失/影子折扣；不解决交付 | global base control `Ω 1.74` 但 `minC .699` 破地板 |
| 全球协调 | 留存 .565、Ω 1.5–1.9；仍可能被消费地板卡住 | global base coordination `T_equity Ω 1.69, minC .699` |
| 交付设计 | `μ` 从 .5 提到 .8 才能把 `.21Y` 提到 `.30Y`；universal 还需 bridge/phase-in | delivery μ=.3 0/7695；μ=.5 4.4%；μ=.8 29.1% |

**结论：** “`θ=1` 同时 `τ=1` 最脆”应改为两条：
1. 作为“同一 q 上叠加两个线性外逃乘数”的 Phase 1 结果，是设定产物，**不能当制度事实**。
2. 作为制度判断，`θ=1` 与 `τ=1` 各有真成本：`τ=1` 压投资/引发资本外流；`θ=1` 压治理/公共投资效率并需要买断。两者不是“叠加两次”更脆，而是“各自管道都要有配套制度”。

---

## 6. 硬问题四：如果真实约束下 `θ=1` 仍不可行，卡在哪？要什么新机制？

**答：在当前 base/high 摩擦下，`θ=1` 仍不可行；不是卡在一个乘数，而是六道门同时卡。** 按主次：

| 卡点 | 结构模型证据 | 需要的机制 | 不调参的边界 |
|---|---|---|---|
| 1. 资本外逃/全球协调 | global base：单边 `m=.60` 留存 .147、`m=.9` 留存 .014、`Ω .520`；`m=.3` 单边 `Ω 1.64` 但留存 .212 仍破空心化 | 全球最低税 + AI 算力/能源登记 + 跨境信息交换 + 居民/登记地征税原则；区域俱乐部不足 | 协调把留存稳定到 .565；无协调时只有低移动性/管制可部分替代 |
| 2. 过渡债务/补偿 | buyout base/high 720/720 债务陷阱；low 154/720；fast H5 债务峰值 .896、通胀 .139；稳态 base/high debt 50× | 国民财富基金/补偿基金、混合支付（基金份额+债券+现金）、债务上限、溢价上限、慢买断 | low 可行也需 H≥5–10；base/high 无可行 H |
| 3. 交付转化 `μ` | θ=1 私人留存=0；`μ=.5` 时消费 `.21Y < .30Y`；delivery μ=.3 0/7695、μ=.5 4.4%、μ=.8 29.1%；universal rate=.3 全灭 | 直达账户、自动登记、降低漏损/遗漏、NIT/定向 taper、universal 的 bridge/phase-in | 融资充足≠消费达标；提高 τ/θ 不能提高 μ |
| 4. 治理/公共投资效率 | `T_equity` 治理成本 .04–.12/GDP；capital base q_gov .570 vs T_tax .713；buyout low 需 `eff_pub=1.0, crowd=+.15` | 公共基金独立治理、绩效审计、竞争性配置、公开披露；治理损失情景上限下移 | base/high 的 `gov_loss` 使 θ=1 很难过；低摩擦是条件，不是常态 |
| 5. 政治合法性/可信度 | politics base 0/1296 viable（B/C/D 全 0），仅 A 低摩擦 144/1296 viable；CC/KC/SI 在买断/税收冲击下破 | 先交付后加税、5–10 年最短安全序列、10–20 年稳序列、时滞≤1、桥接、补偿承诺可核查 | 单纯拉长过渡不提高可行性；H=20 只是把压力后移 |
| 6. 税基定义/征管 | q_admin .70–1.00；global `capital_hollowing`；buyout `buyout_incomplete` 999+ | AI 任务/算力登记、利润归属规则、征管能力建设（AC≥.60）、1–2 年时滞显式化 | 税基不是“GDP 的固定比例”；`cap_inc=Y` 只在无劳动稳态下成立 |

**结论：** 如果只允许“调一个参数”，答案是 **没有**。`θ=1` 需要一组互补制度同时成立：**全球/区域协调或低移动性 + 可信慢买断 + 高 μ 交付 + 高治理效率 + 政治可信度**。这也解释了为什么低摩擦 154 条可行、base/high 0 条。

---

## 7. 硬问题五：如果 `θ=1` 可行，时间表、政策序列与代价

### 7.1 可行条件（低摩擦下界）

`p2_buyout` low 档设定：`gov_loss 0`、`m=.30`、`μ=.80`、`eff_pub=1.0`、`crowd=+.15`、`a_cap=.95`、`dCap=.90`；`p2_global` 低移动/协调；`p2_delivery` μ≥.8。这是“制度理想化”的下界，不是 base 现实。

### 7.2 低摩擦可行买断路径（`p2_buyout`，`low`，`viable` 中位/代表）

| 顺序 | H（年） | 债务峰值/GDP | 通胀峰值 | minC | 期末 K/Y | 期末 Y_end_index | 治理成本/GDP | 期末 A/GDP | q_eff |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| expropriation | 1 | .390 | .020 | .305 | 2.62 | .759 | .041 | .786 | .805 |
| buyout-first | 5 | .896 | .139 | .300 | 2.57 | .759 | .042 | .805 | .805 |
| buyout-first | 10 | .742 | .085 | .300 | 2.62 | .766 | .042 | .805 | .805 |
| mixed | 10 | .643 | .113 | .300 | 2.60 | .764 | .042 | .805 | .805 |
| mixed | 20 | .520 | .069 | .303 | 2.73 | .780 | .043 | .796 | .805 |
| tax-first | 20 | .701 | .068 | .357 | 2.81 | .781 | .040 | .579 | .805 |
| tax-first | 30 | .433 | .054 | .357 | 2.91 | .797 | .041 | .584 | .805 |
| buyout-first | 20 | .587 | .057 | .305 | 2.80 | .787 | .044 | .787 | .805 |

（数据：`agents/p2_buyout/outputs/model_grid.csv`，route D, calibration low, viable=True, 按顺序/H 中位。）

### 7.3 一条可执行的 20 年序列（低摩擦 + 协调/低移动性）

| 阶段 | 年份 | 财政/税收 | 股权/买断 | 交付 | 治理/国际 | 目标指标 |
|---|---:|---|---|---|---|---|
| 0 能力建设 | 0–2 | 维持 τ≤.20–.25；建 AI 算力/能源/数据登记与征管 | 建立国民财富基金/买断账户；不启动大规模买断 | 先修交付：直达账户、自动登记、桥接，覆盖≥.8、μ≥.8 | 推进全球最低税/信息交换；AC≥.60 | `minC≥.30`，`Ω≥1`，债务≤.73 |
| 1 基金积累 | 2–5 | τ 逐步到 .25–.35；基金留存部分收益 | 研究买断定价（premium≤.15）、补偿工具组合 | 交付先于加税；时滞≤1 | 公共基金治理规则、审计；CC≥.65 | 债务不破 .73；通胀≤.05 |
| 2 分期买断 | 5–15 | τ 保持 .20–.35；税融资 + 基金 + 债券混合 | θ 线性/阶梯到 1（H≈10–15）；优先 mixed；不做 H=1 冲击 | universal/NIT 按财政就绪度扩展；保留 bridge | 公共投资效率≥.75；资本合作 KC≥.50 | 债务峰值 .5–.65；`minC` 贴 .30 |
| 3 终局巩固 | 15–20 | τ 降到 .15–.20（或 0），保留征管 | θ=1；基金分红进入预算；公共投资按绩效 | 全民分红/社会分红，μ≥.8、覆盖≥.9 | 合法性 SI≥.55；治理成本≤.04–.045 | `Ω≥1`、`A/GDP≈.7–.8`、`Y_end≈.76–.8` |

**代价：** 债务峰值/GDP 约 .43–.65（20 年 mixed/tax-first），消费谷底 `.30–.36`，通胀峰值 `.05–.07`，治理成本/GDP `.04`，期末 K/Y 2.6–2.9，期末 Y_end_index `.76–.80`（相对无税无股权基准）。**比 5 年 buyout-first 更稳**：5 年路径债务峰值 .896、通胀 .139，已贴债务上限；不建议作为“最快安全路径”。

### 7.4 与 `T_tax`、`T_mixed`、B 税为主的同口径比较（buyout low, `gA=.30`）

| 终局 | A/GDP | K/Y | Y_end_index | minC/Cmin | 债务期末 | 治理/GDP | q_eff | 评价 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `T_tax` | .775 | 1.12 | .479 | 1.02 | 0 | .016 | .805 | 低摩擦可行但资本/产出最低；纯税不买断 |
| `T_equity` | .786 | 2.60 | .756 | 1.02 | 0 | .042 | .805 | low 可行；base/high 债务陷阱 |
| `T_mixed(.35/.5)` | .533 | 2.78 | .784 | 1.02 | 0 | .025 | .809 | 保留资本最多，但公共收入最低 |
| `T_buyout`（low 中位） | .786 | 2.62 | .759 | 1.02 | 0 | .042 | .805 | 与 T_equity 接近；成本在过渡期 |
| `T_dual` | .786 | 2.60 | .756 | 1.02 | 0 | .042 | .805 | 会计极限，不作制度排名 |

**同口径结论：** 低摩擦下 `T_equity` 与 `T_buyout` 的终局几乎一样（`A .786`、`K 2.6`、`Y .756–.759`、`gov .042`）；买断只是把 `θ` 从 0 走到 1 的过渡成本显式化，不改变终局 q。`T_tax` 的 `K/Y` 只有 `1.12`、`Y .479`，是低摩擦下仍最“压资本”的路线。`T_mixed` 的 `A` 最低，但 `K/Y` 最高；如果政治目标是保留私人投资，`T_mixed` 有交换价值。

---

## 8. 失败、角点、非单调与模型间分歧（全部保留）

### 8.1 全网格失败计数

| Agent | 全网格 n | viable | success | 主导失败门 / 观察 |
|---|---:|---:|---:|---|
| capital | 234 | 44 | 72 | consumption 74、capital_flow 63、governance 28；角点 90 条仅 16 success；gA .10/.30/.60 success 19/24/29 |
| buyout | 2,199 | 162 | 352 | debt 1,790、debt_trap 1,596、consumption 1,306、buyout_incomplete 1,098、inflation 454；low 154/720，base/high 0/720 |
| global | 3,600 | 363 | 355 | consumption_floor 1,888、debt 792、capital_hollowing 413、fiscal_gap 8；控制 132 / 协调 105 / 碎片 82 / 单边 36 |
| delivery | 23,085 | 2,573 | 2,573 | omega 11,295、econ 9,217；existing 30.3% > NIT 10.2% > universal 8.4% > combo 4.5% > public_goods 1.3%；μ=.3 0/7695、μ=.5 4.4%、μ=.8 29.1% |
| politics | 6,480 | 144 | 254 | Omega 3,463、minC 2,763、social 110；viable 全部来自 A 路低摩擦；B/C/D viable 0；时滞 2 年/低 μ 的 trap_lag 破 Ω 与 minC |

### 8.2 非单调/角点

- capital：`gA` 越高，success 19→24→29；但高 gA 不消除 capital_flow/governance；`T_mixed` 的 success 随强度非单调（低强度 .25/.25 最稳，.5/.5 常破消费）。
- global：`Ω_min` 沿政策水平非单调；成功率集中在中间 τ/θ≈.5–.75；`τ=1` 或 `θ=1` 角点普遍回落（悬崖）；144 个制度×m×gA×档位组内 Ω 非单调。
- buyout：长 H 降低债务峰值/通胀；短 H 在 low 也触 50× 债务护栏角点；premium 0/15/30 可行域递减；96 行非单调/振荡标记；4 条 base 代表路径全部 debt 50×。
- delivery：gA .10→.30 通过率上升、.30→.60 回落；universal rate=.3 全灭；public_goods/combo 低财政全灭。
- politics：债务先升后降、CC 先降后升、SI 随覆盖回升；trap_long/trap_taxfirst/trap_credit/trap_debt/trap_lag 全部保留；`shortest_safe` 仅 A 路低摩擦，`steadier` 仅 B 路但不可行。

### 8.3 模型间分歧（不强行调和）

1. **`θ=1` 是否 viable：** capital base `T_equity` `viable=False`（capital_flow）但 `phase2_success=True`；buyout low `T_equity` `viable=True`；global coordination `T_equity` `viable=False`（consumption_floor）但 `phase2_success` 亦然；politics base 所有 B/C/D `viable=0`。分歧来自**各模型绑定门不同**：资本外流、消费地板、治理、政治门。应保留为“条件可行域”，不是“一个总答案”。
2. **`T_tax` 的消费失败：** capital 的 `.15` 是 `TM_ent=.30` 固定 + `μ=.5` 的设定；delivery 的 μ=.5 4.4% 通过；buyout low `T_tax .305` 可过。**不要把 capital 的 `.15` 当作资源不足证据**；它是待遇上限/交付技术问题。
3. **buyout 的 `T_dual`/`T_tax` 标签：** buyout 的 `T_dual` 数值接近 `T_equity`，且 low `T_tax` 被 `buyout_incomplete` 标成 `viable=False`；这是实现口径差异，已在汇总中标注，不据此做制度排序。
4. **politics 的绝对水平：** 其路径 `Y` 随 `gA` 复利到数千，不能与 capital/global 的 `Y_end_index` 直接比；只看政治门/顺序相对结论。

---

## 9. 文件、复跑与校验

### 9.1 综合产物

- `results/Phase2_model_zoo_summary.csv`：五 Agent `zoo_rows` 合并，4,234 行；保留 31 列 schema，另加 `source_file`、`consumption_floor_ratio`。
- `results/Phase2_model_zoo_compact.csv`：按 `agent×model×calibration×route×terminal` 汇总 n、viable、success、中位数与首门。
- `results/Phase2_fullgrid_counts.csv`：各 Agent 全网格/校准的 n、viable、success、首要门。
- `results/Phase2_terminal_comparison.csv`：跨模型终局/制度/校准的关键行列（56 行，原始口径）。
- `results/canonical/Phase2_model_zoo_canonical.csv` / `_compact.csv`：4,234 行 + `minC_ratio`、`claim_eff`、`eval_status`、`dual_impl_class` 等统一列。
- `results/canonical/Phase2_terminal_canonical.csv` / `_summary.csv`：56 行终局同口径表及按 agent/calibration/terminal 的中位数汇总。
- `results/canonical/Phase2_T_dual_audit.csv`：11 行 `T_dual` 审计（`tax_equivalent` / `equity_equivalent`）。
- `results/canonical/CANONICAL_EVALUATION_CN.md` / `.md`：口径说明。
- `results/figs/fig0_fullgrid_success.png`、`fig1_terminal_scatter.png`（canonical：`minC_ratio` vs `A/GDP`，`T_public_full` 以 × 标记）、`fig2_global_m_theta1.png`、`fig3_buyout_low_horizon.png`（`minC_ratio`）。
- 各 Agent 原生产物：`agents/<agent>/outputs/{zoo_rows,model_grid,paths,failures}.csv`、`figs/`、`logs/run.log`、`params.json`、`report.md`、`SHA256SUMS.txt`。

### 9.2 复跑

```bash
cd /home/user/p2_work/P5_work_20261222/phase2_20261223
python3 scripts/build_phase2_summary.py      # 末尾自动调用 build_canonical_evaluation.py
python3 scripts/make_phase2_summary_figs.py
python3 scripts/audit_phase2_outputs.py
# 各 Agent
python3 agents/p2_capital/scripts/p2_capital_model.py
python3 agents/p2_buyout/scripts/run_buyout.py
cd agents/p2_global && python3 scripts/run_global_model.py && python3 scripts/make_figures.py
python3 agents/p2_delivery/scripts/run_delivery.py
python3 agents/p2_politics/scripts/run_grid.py
```

### 9.3 不变性/账本

- Phase 1 文件未改；`logs/phase1_frozen_refs.sha256` 已冻结。
- 五个 Agent `ledger_gap_max` 最大 7.22e-16 ≤1e-8；没有隐藏未融资缺口。
- 所有失败/角点/非单调都保留在各自 `failures.csv`/`model_grid.csv`/`paths.csv`。

---

## 10. 硬问题逐条回答（压缩版）

1. **`A_end/GDP=1` 是否闭合？** 在无劳动、`q=1`、无治理/公共投资扣减时是恒等式；结构模型 `A_end/GDP` 0.3–0.9，是捕获损失，不是账本残差；账本 `ledger_gap=0` 仍闭合。
2. **四种终局？** `T_tax` 高公共流入、低资本/投资、消费常破；`T_equity` 高投资/产出但治理与补偿门；`T_mixed` 保资本但公共收入低；`T_buyout` 低摩擦可行、base/high 债务陷阱；`T_dual` 只是会计极限（`equity_div=0`）。
3. **“θ=1 且 τ=1 最脆”是制度真命题吗？** 不是；Phase 1 的 `.058` q 是 `flight_tau+flight_theta` 相加的设定产物。结构模型中 `T_dual` 不额外崩塌；但 `τ=1` 的资本外流/投资停滞、`θ=1` 的治理/买断/交付成本各自真实。
4. **如果 θ=1 不可行，卡在哪？** base/high 下：资本流动/全球协调、过渡债务/补偿、交付 μ、治理效率、政治合法性、税基定义。需要全球最低税+算力登记+信息交换、可信慢买断/基金、μ≥.8 交付、公共基金治理、先交付后加税；不是单参数。
5. **如果可行，时间表与代价？** 仅 low 摩擦（`minC_ratio` 口径）：20 年 mixed 路径债务峰值/GDP .52、通胀 .069、`minC_ratio 1.01`、`K/Y 2.73`、`Y_end .780`、治理 .043；10 年 mixed .643/.113/1.00；5 年 buyout-first .896/.139/1.00。5 年最快但贴上限，20 年更稳；base/high 无可行时间表。所有可行路径的 `minC_ratio` 都在 1.0–1.2，没有宽裕余量。

---


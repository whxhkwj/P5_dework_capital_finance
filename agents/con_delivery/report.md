# P5 con_delivery 报告：消费地板 / 配给交付约束

Agent：`con_delivery`　日期：2026-12-22　引擎副本：`engine/china_macro_model_p5.py`
规范：`P5_model_spec.md`、`P5_research_protocol.md`、`shared/p5_core_grids.md`（只读）。

## 1. 任务与口径

在 A（外生 κ）/ B（资本收入税 τ^K）/ C（税 + 公共股权 θ）三路分别叠加交付约束：
`mu_TM, phi_max, resp, transfer_design(existing/universal), univ_rate, transfer_leakage, coverage_omit`。
先单因子，再关键组合（baseline / repair / leakage / universal），三路均跑，未只跑一路。

P5 基准：`sCap=0, ES=0, EW=0, trans_share=1, ration_finance=True, T=80, chi_endog=False,
eta=0.40, eta_theta=0, gov_loss=0, flight_tau=flight_theta=0, erosion=0, theta_max=1,
dCap=0.73, B_gov0=0.685, land0=0.036, phi_base=0.15, Cmin=q·w·LS=0.30`。

成功判据（`phase2_success`，spec §5）：`min_{t≥1} Ω_t ≥ 1` 且 `min_t C_t ≥ Cmin`
且无债务崩、无社会崩、账本闭合（`ledger_gap_max ≤ 1e-8`）。不要求 Urem→0。

## 2. 运行规模与账本验收

| 指标 | 值 |
|---|---|
| 总运行数 | 2525 |
| 通过（phase2_success） | 727（28.8%） |
| 失败 | 1798 |
| 账本未融资缺口 `ledger_gap_max` | **0.000e+00**（≤1e-8 断言通过） |
| `B_gov/Y` 最大值 | 0.7721（弱融资 universal 早期窗口，B 路 gA=.145, τ^K=1, μ=.8, ur=.5） |
| `H_debt/Y` 最大值 | 0.0000（sCap=0，软信贷全程 0） |
| 触发 `debt_crash` 标记的行 | 291（其中仅 3 行债务为**绑定门**；其余先被 omega/econ 门拦截） |
| 社会崩 `social_crash` | 1 行（B repair, gA=.10, τ^K=0, θ=0, κ=0；stress 0.540，连续 10 期触发；该行先被 omega 门拦截） |
| 全局 `minC` | 0.0092；全局 `Omega_min` | 0.0000 |

账本口径核对（spec §3、§8）：
- tax/equity 模式下 P4 的 `tax[t-1]`、`levy[t-1]`、`ration_budget=κY` **未再单独计入**一般预算；
  `A_t` 为唯一资本融资账户（引擎财政块 `base_revenue = A_t + land + bridge`）。
- A（kappa）模式下 P4 `tax/levy` 与 `A_t=κY` 并列，属规范允许的 P4 兼容诊断口径，未混称内生融资结果。
- `A_t` 分解：B 路 `tax_cap`；C 路 `tax_cap + equity_div`；`levy=0`（基准 ai_levy=0）。无重复记账。
- parity 自检：引擎副本相对权威引擎 full-absorption 逐数组最大差 `4.44e-16`，PASS。

## 3. 单因子锚点结果（各路锚点：A κ=.75 / B τ^K=.75 / C τ^K=.5,θ=.5）

锚点基线：μ=.50, φ_max=.65, resp=.50, existing, leak=0, omit=0。三路结论一致。

| 扫描维度 | 档位 | minC（三路同值） | Omega_min（A/B/C） | 绑定门 | 结论 |
|---|---|---|---|---|---|
| μ_TM | 0.30 | 0.177 | 1.879 / 1.727 / 1.789 | econ | 地板破裂 |
| μ_TM | 0.40 | 0.242 | 同上 | econ | 地板破裂 |
| μ_TM | **0.50** | **0.307** | 同上 | none | 刚过地板（余量仅 0.007） |
| μ_TM | 0.60 | 0.372 | 同上 | none | 过 |
| μ_TM | 0.80 | 0.500 | 同上 | none | 过 |
| φ_max | 0.50 | 0.232 | 2.443 / 2.203 / 2.272 | econ | 替代率上限不足 |
| φ_max | **0.65** | **0.307** | 1.879 / 1.727 / 1.789 | none | 过 |
| φ_max | 0.80 / 1.00 | 0.307 | 同上 | none | 边际无增益（已触顶） |
| resp | 0.25 | 0.182 | 3.054 / 2.807 / 2.907 | econ | 响应不足 |
| resp | **0.50** | **0.307** | 1.879 / 1.727 / 1.789 | none | 过 |
| resp | 0.75 | 0.307 | 同上 | none | 过 |
| leak | 0.10 | 0.275 | 1.879 / 1.727 / 1.789 | econ | μ=.5 下漏损 10% 即破地板 |
| leak | 0.20 | 0.242 | 同上 | econ | 破 |
| leak | 0.30 | 0.210 | 同上 | econ | 破 |
| omit | 0.05 / 0.10 / 0.20 | 0.307 | 同上 | none | 锚点压力低，覆盖遗漏未触发社会门 |

**单因子要点**
- 地板 `minC≥0.30` 的交付边界很窄：μ_TM 必须 ≥0.50、φ_max ≥0.65、resp ≥0.50，且漏损须为 0（μ=.5 时 leak≥.10 即破）。
- μ_TM 是消费转化率，**不抬高配给账单 B_net**；而 φ_max/resp 抬高转移支付规模，会把 Ω 门向外推（见 §5）。
- 覆盖遗漏在锚点不破坏消费地板，只影响压力 `stress`；本网格内社会门未成为绑定约束（stress 峰值 0.541，仅 1 行短 streak）。

## 4. 三路 baseline 最低融资杠杆（默认交付参数）

### A 路（kappa，existing）

| gA | 最低通过 κ | 备注 |
|---|---|---|
| 0.10 | 无（全破） | κ≥.50 时 Ω 过，但 econ 绑定：minC=.284 <.30 |
| 0.145 | 0.50 | |
| 0.30 | 0.50 | |
| 0.60 | 0.50 | |
| 1.00 | 0.50 | |
| 1.50 | 0.50 | |

### B 路（tax，existing）

| gA | 最低通过 τ^K |
|---|---|
| 0.10 / 0.145 / 0.30 / 0.60 / 1.00 / 1.50 | 0.50（各 gA 一致） |

τ^K=0 时无资本融资，Ω=0；τ^K<.50 时 Ω 门或 econ 门绑定。

### C 路（equity，existing，φ_max=.65）

| τ^K | 最低通过 θ |
|---|---|
| 0.00 | 0.50 |
| 0.15 | 0.50 |
| 0.50 | 0.00 |
| 0.75 | 0.00 |
| 1.00 | 0.00 |

税为主（τ^K≥.50）时公共股权可取 0；纯股权（τ^K=0）时 θ≥.50 才能覆盖配给账单。

## 5. repair（强交付）与 baseline 对比

repair 参数：μ=.80, φ_max=1.00, resp=.75, existing, leak=0, omit=0。

| 路 | baseline 通过率 | repair 通过率 | 说明 |
|---|---|---|---|
| A | 15/30 | 14/30 | 强交付抬高配给账单 B_net，Ω 门外移：gA≥.30 时最低通过 κ 由 .50 升到 .75 |
| B | 33/90 | 14/30 | 同上；φ/resp  generosity 提高转移规模，融资门替代消费门成为约束 |
| C | 210/375 | 90/125 | 股权路缓冲最大，repair 通过率 72% |

关键权衡：**提高 φ_max/resp 放松 econ 门的同时恶化 omega 门**；μ_TM 单独上调只改善消费、不加账单。强交付不是免费修复，需要更高的资本索取配套。

## 6. 漏损 / 覆盖遗漏压力（leakage 阶段）

- 按 μ_TM 分组通过数（A/B/C 合计）：μ=.30 → **0/96**；μ=.50 → **0/96**；μ=.80 → **288/486**。
- 中位数 minC 随漏损单调下降（μ=.80：leak .10→.399，.20→.398，.30→.346；μ=.50：.275/.242/.210；μ=.30：.158/.138/.119），无反常回摆。
- 覆盖遗漏（.10/.20）不改变 Ω_min 与 minC，仅抬升 stress；本网格未触发社会崩。
- 结论：**漏损是消费地板的硬约束**；在 μ=.50 附近，leak≥.10 即不可维持；只有 μ=.80 且 leak≤.30 的组合保留通过空间。

## 7. universal 社会分红

| 路 | 通过数 / 总数 | 绑定门 |
|---|---|---|
| A | 21/192 | omega 36、econ 132、debt 3、通过 21 |
| B | **0/192** | 全部 omega（早期窗口 Ω<.1） |
| C | **0/324** | 全部 omega |

A 路仅有的通过组合：μ=.80、univ_rate≥.40、κ≥.50（ur=.40/.50；κ=.50/.75/1.00）。

机制说明（引擎口径）：universal 下人均分红消费 = μ_TM·univ_rate·w；本网格 μ≤.80、ur≤.50，
人均转移消费上限 .40，而 μ=.50 时即使 ur=.50 也只有 .25 < .30 地板。B/C 路在早期窗口
Ω 先破裂：τ^K=1、θ=1 的终局索取也补不上起步期账单（见 §8）。universal 设计在当前
参数区间内**不能独立维持 minC≥.30**，需要更高的 ur（≥.60@μ=.5）或配套融资。

## 8. θ=1 / τ^K=1 终局角落（C 路 baseline，existing）

| gA | (τ^K,θ) | μ | Ω_min | minC | 通过 |
|---|---|---|---|---|---|
| .145–1.50 | (1,1) | .30 | 2.517–2.055 | 0.177 | 否（econ） |
| .145–1.50 | (1,1) | .50 | 同上 | 0.307 | 是 |
| .145–1.50 | (1,1) | .80 | 同上 | 0.460–0.503 | 是 |
| .145–1.50 | (1,0) | .50 | 2.517–2.060 | 0.307 | 是 |
| .145–1.50 | (0,1) | .50 | 3.145–2.162 | 0.307 | 是 |
| .145–1.50 | (0,0) | 任意 | 0.000 | 0.009–0.076 | 否（无索取） |

- τ^K=1 时 `equity_div=0`，`A_t = q·cap_inc`；θ=1、τ^K<1 与完全公共索取等价
  （spec §3），但增长抑制/治理成本不同（本基准 eta_theta=0、gov_loss=0，为理想上界）。
- 终局角落能否过，**卡在交付侧 μ_TM≥.50，而不在索取侧**：τ/θ 拉满后 Ω 充裕，地板破裂只来自转移消费转化不足。
- (τ=0, θ=0) 无任何资本索取，Ω=0、minC 接近 0，是明确不可行角点。

## 9. 负结果与失败门清单

- **econ 门（minC<.30）**：862 行。主因 μ_TM≤.40、φ_max=.50、resp=.25、漏损≥.10、
  或 universal ur≤.50 且 μ≤.50。低 gA=.10 在 A 路即使 κ=1 也破地板。
- **omega 门（Ω_min<1）**：933 行。弱融资（κ≤.25、τ^K≤.25、θ≤.15 且 τ^K≤.15）
  早期窗口账单覆盖不足；强交付（高 φ/resp）会额外推高 B_net。
- **debt 门**：291 行带债务标记，绑定门仅 3 行；全部为早期窗口 B_gov/Y 略破 dCap=.73
  （最大 0.7721），H_debt/Y=0；未出现软债触顶。
- **social 门**：1 行触发 `social_crash`（B repair 零融资角点，stress 0.540 连续 10 期），
  但该行 Ω_min=0.054 先被 omega 门拦截，社会门未成为独立绑定约束；其余 23 行 stress>.50 未达连续期数。
- **ledger 门**：0 行；`ledger_gap_max=0`，账本闭合。
- 全部失败、覆盖遗漏、地板破裂与非单调点均保留在 `outputs/constraint_grid.csv`（2525 行），
  未做挑选；`failures.csv` 为 1798 行未通过子集。

## 10. 文件清单与复现

```
agents/con_delivery/
├── engine/china_macro_model_p5.py        # 隔离引擎副本（未改 P4/P3/共享根）
├── scripts/run_constraint_grid.py        # 网格扫描驱动（单因子 + 5 阶段组合）
├── scripts/make_figs.py                 # 出图
├── outputs/constraint_grid.csv           # 全量网格（含全部失败行）
├── outputs/frontier.csv                  # 各路 × gA × 阶段 最低通过杠杆
├── outputs/failures.csv                  # 未通过子集（含绑定门）
├── figs/minC_vs_params.png               # minC vs 交付约束（6 面板）
├── figs/repair_boundary.png              # 最低融资杠杆 vs gA：baseline/repair
├── figs/failure_gate_map.png             # A/B/C 失败门分类图
├── figs/stress_leakage.png               # stress 峰值 vs omit；minC vs leak
├── logs/run.log                          # 运行日志
├── params.json                           # 参数网格与模型设置
├── report.md                             # 本报告
└── SHA256SUMS.txt                        # 脚本/CSV/图/报告/日志校验和
```

复现：`python3 scripts/run_constraint_grid.py`（约 9 s，2525 次运行），
再 `python3 scripts/make_figs.py`。

## 11. 局限与未决

1. 本扫描为无反应上界（flight=0、erosion=0、eta_theta=0、gov_loss=0）；真实税基侵蚀/
   投资反应由其他约束 Agent 叠加，本报告 Ω 边界偏宽松。
2. universal 仅扫到 ur=.50；地板要求的临界 ur 未在本目录标定，留待后续补充。
3. 过渡路径（5/10/20/30 年 phase-in）未在本约束分路展开，由过渡路径 Agent 处理。
4. 债务早期窗口破 dCap 的 291 行，是否可用 bridge/显性借款空间吸收，需结合财政债务分路复算。

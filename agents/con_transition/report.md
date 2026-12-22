# P5 约束 Agent 报告：过渡路径 / 时间（con_transition）

日期：2026-12-22　引擎副本：`agents/con_transition/engine/china_macro_model_p5.py`
脚本：`run_transition.py`　网格：180 次运行（A 60 / B 60 / C 60），T=80（1 期=1 年）。

## 1. 任务与路径设定

从 P4 当前制度 `sCap=.12, trans_share=.5, tau_K=.15, theta=0` 逐步过渡到 P5 彻底去工作化
` sCap=0, trans_share=1`，并到 `tau_K=1` / `theta=1`。全部使用引擎路径参数
` sCap_path / trans_share_path / tau_K_path / theta_path / approp_rate_path`，未用常数参数冒充路径。

- **A（kappa，外生诊断）**：sCap .12→0，trans_share .5→1；κ 三种处理：路径 .5→1、固定 1、固定 .5；
  gA ∈ [0.145, 0.30, 0.60, 1.00]，μ_TM=.5。
- **B（tax）**：sCap .12→0，trans_share .5→1，τ^K .15→1，θ=0；gA 同上，μ_TM ∈ [.30, .50, .80]。
- **C（equity）**：sCap .12→0，trans_share .5→1，三种终点：
  ① τ .15→1, θ=0；② θ 0→1, τ=.15；③ 混合 τ .15→.5, θ 0→1；gA 同上，μ_TM=.5。

速度：shock（1 期跳变）与 gradual（5/10/20/30 年 phase-in）。
固定参数（P5 共享网格口径）：`chi_endog=False, ration_finance=True, transfer_design='existing',
phi_max=.65, phi_base=.15, resp=.5, eta=.40, eta_theta=0, gov_loss=0,
flight_tau=flight_theta=0, theta_max=1, leakage=0, coverage_omit=0, dCap=.73, B_gov0=.685, land0=.036`。

> 引擎路径 bug 已修：kappa 模式 `ration_budget` 原先用常数 `par.approp_rate`，
> 本副本改为使用路径值 `appr_t`（支持 `approp_rate_path`）；B/C 路不受影响。

## 2. 账本验收硬条件（spec §8）

| 验收项 | 结果 | 判据 |
|---|---|---|
| `ledger_gap_max`（未融资缺口最大值） | **1.11×10⁻¹⁶** | ≤ 1×10⁻⁸ ✔ |
| 显性债务 `B_gov/GDP` 最大值 | 0.730（= dCap 边界，10 次运行触顶但未突破） | ≤ dCap=.73 ✔ |
| 软债 `H_debt/GDP` 最大值 | 0.0466 | ≤ hCap=.05 ✔ |
| `debt_crash` 次数 | 0 | — |
| `social_crash` 次数 | 0（stress 峰值 0.074 < 阈值 .50） | — |
| 重复记账检查 | B/C 路 `A_t = tax_cap(+equity_div+levy)`，未再单独计入 P4 tax/levy/ration_budget；A 路 κ 为额外索取，tax/levy 按 P4 并列（spec §3） | ✔ |

注：引擎 legacy 早期就业门 `early_collapse` 在全部 180 次运行触发——这是 P5 去工作化设定下
市场就业份额机械跌破早期地板所致；Plan A `phase2_success` 判据（spec §5）不要求该门，
故不计入断裂，仅在此标注。

## 3. 核心问题回答

### 3.1 有没有一条不断裂的过渡路？

**有，但不是全参数可行。** 在无资本外逃、无治理损失、η_θ=0 的理想上界设定下：

- A 诊断路 60/60 全程通过（Ω≥1、minC≥.30、债务/社会不崩）；
- B 税路存在全程不断裂路径（32/60 通过）；
- C 股权路存在全程不断裂路径（49/60 通过）。

断裂共 **39/180（21.7%）**，集中在两类陷阱：高 gA（≥.6）+ 长 phase-in（20/30 年）的中期 Ω<1；
以及 B 路 μ_TM=.30 的消费地板（交付侧）。失败点全部保留在 `failures.csv`，未删除。

### 3.2 Shock（1 期跳变）是否必炸？

**不必炸。**

| 路线 | shock 成功率 | 失败构成 |
|---|---|---|
| A | 12/12 = 100% | — |
| B | 8/12 = 66.7% | 4 次失败全部是 μ_TM=.30 破消费地板（econ），不是速度本身 |
| C | 12/12 = 100% | — |

反向发现：**拖太长反而掉陷阱**。1/5/10 年 phase-in 成功率并列 88.9%；20 年降到 63.9%，
30 年降到 61.1%。机理：长 phase-in 把过渡期内的公共账单（ES 国企亏损 + 工赈 + 现金转移）
拖长，而 τ/θ 爬坡缓慢，中期（t≈3–8 年）Ω 跌到 1 以下；短 phase-in 尽快关掉国企蓄水池、
把公共索取顶上去，中期 Ω 反而更厚。

### 3.3 最佳年份数？

本网格内 **1 / 5 / 10 年 phase-in 成功率并列最高（88.9%）**，稳健区间 **≤10 年**；
没有证据支持拖到 20–30 年。若以"中期 Ω 留最厚缓冲"为标准，短 phase-in（1–5 年）在高 gA 下
Ω_min 更高（见 `frontier.csv` 的 `best_omega_min`）。

### 3.4 哪种终点最稳（τ=1 vs θ=1 vs 混合）？

C 路三终点对比（μ=.5，全部 gA）：

| 终点方案 | 成功率 | 高 gA(.6,1.0) 成功率 | 最差 Ω_min | 评价 |
|---|---|---|---|---|
| 混合：τ .15→.5，θ 0→1 | **17/20 = 85.0%** | **7/10 = 70.0%** | 0.703 | **最稳**；高 gA 下缓冲最好 |
| 税为主：τ .15→1，θ=0 | 16/20 = 80.0% | 6/10 = 60.0% | 0.634 | 次之；τ=1 增长抑制最强（g_eff 随 ητ 下压） |
| 股权为主：θ 0→1，τ=.15 | 16/20 = 80.0% | 6/10 = 60.0% | 0.637 | 次之；本设定 gov_loss=0 下与纯税接近 |

结论：**混合终点（部分资本税 + 公共股权）最稳**；纯 τ=1 在增长抑制上代价最大，纯 θ=1 在
零治理损失假设下可行，但其稳健性高度依赖 `gov_loss=0 / flight_theta=0` 这两个上界假设。

## 4. 路线结果汇总

| 路线 | 运行数 | 通过 | 成功率 | Ω_min 区间（通过样本） | 最差陷阱（Ω_min / minC / 门） |
|---|---|---|---|---|---|
| A kappa | 60 | 60 | 100% | 1.046 – 3.073 | κ=.5 固定, gA=1.0, yr30：Ω=1.046, minC=.307, none（仍通过） |
| B tax | 60 | 32 | 53.3% | — | τ→1, gA=1.0, μ=.3, yr30：Ω=.634, minC=.177, econ/omega |
| C equity | 60 | 49 | 81.7% | — | τ=1/θ=0, gA=1.0, yr30：Ω=.634, minC=.307, omega |

失败门分布：econ（消费地板）16 次，omega（覆盖不足）23 次；debt / social / ledger 均为 0。
B 路 μ_TM=.30 的 20 次运行全部破消费地板（minC=.177 < Cmin=.30），与速度无关，属交付侧约束；
其余 omega 失败集中在 yr20/30 且 gA≥.6。

## 5. 速度 × 成功率（全路线）

| phase-in 年数 | 通过/总数 | 成功率 |
|---|---|---|
| 1（shock） | 32/36 | 88.9% |
| 5 | 32/36 | 88.9% |
| 10 | 32/36 | 88.9% |
| 20 | 23/36 | 63.9% |
| 30 | 22/36 | 61.1% |

## 6. 失败与陷阱清单（保留全部负面结果）

- **长 phase-in 中期 Ω 陷阱**：yr20/30 + gA≥.6，Ω 谷底 0.63–0.95；B 12 次、C 11 次 omega 门。
- **低 μ_TM 消费地板陷阱**：B μ=.30 全速度失败，minC=.177；转移消费转化不足，与融资速度无关。
- **债务触顶边界**：10 次运行 `B_gov/GDP` 到 0.730（dCap），全部位于 yr30 高 gA；未突破，无 debt_crash。
- **A 路诊断口径警告**：A 路 κ 是外生可征用比例（spec §3），其 100% 通过不能读作内生融资可行结论；
  B/C 路才是内生资本税/股权融资结果。

## 7. 局限与未做

- 资本外逃/税基侵蚀（`flight_tau/flight_theta, erosion`）、治理损失（`gov_loss`）、股权增长抑制
  （`eta_theta`）本轮均取 0（理想上界）；真实反应区间由对应约束 Agent 叠加。
- 转移设计只扫了 `existing`；`universal` 社会分红方案未在本约束网格展开。
- 路径形状为线性 phase-in；未试阶梯、前快后慢等其他过渡曲线。
- Ω 尾部随资本复利发散（B_net 收敛而 A_t 复利），图件对 Ω 显示截断到 3.0，原始序列完整保留在 CSV。

## 8. 产物清单（绝对路径）

- 脚本：`/home/user/p2_work/P5_work_20261222/agents/con_transition/run_transition.py`
- 网格：`/home/user/p2_work/P5_work_20261222/agents/con_transition/outputs/path_grid.csv`
- 逐期序列：`/home/user/p2_work/P5_work_20261222/agents/con_transition/outputs/path_timeseries.csv`
- 前沿：`/home/user/p2_work/P5_work_20261222/agents/con_transition/outputs/frontier.csv`
- 失败：`/home/user/p2_work/P5_work_20261222/agents/con_transition/outputs/failures.csv`
- 图件：`figs/fig1_timeseries.png`（路径 Ω/消费/债务时间序列）、`figs/fig2_speed_success.png`
  （速度 vs 成功率）、`figs/fig3_abc_compare.png`（A/B/C 对比）
- 日志：`logs/run.log`；参数：`params.json`；校验和：`SHA256SUMS.txt`

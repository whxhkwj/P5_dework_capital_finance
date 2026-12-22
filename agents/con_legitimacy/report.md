# P5 约束 Agent：合法性 / 社会稳定 / 配给合法性报告

Agent: `con_legitimacy`（约束分路 6：合法性/社会稳定）
日期: 2026-12-22
工作目录: `/home/user/p2_work/P5_work_20261222/agents/con_legitimacy/`
引擎副本: `engine/china_macro_model_p5.py`（与共享引擎 `engine/` 同步；未改 P4/P3/共享根/其他 Agent 目录，未推 git）。

## 1. 任务与设定

彻底去工作化基准：`chi_endog=False, sCap=0, trans_share=1, ration_finance=True, T=80`；其余参数沿用引擎默认（`phi_base=0.15, resp=0.50, eta=0.40, dCap=0.73, B_gov0=0.685, land0=0.036, alpha_s=0.60, stress_thresh=0.50, soc_period=10, q=0.30`）。

三路全部扫描（不只一路）：
- **A（kappa，外生可征用）**：`gA [0.145,0.30,0.60,1.00,1.50] × κ [0,.25,.50,.75,1.0] × μ_TM [.30,.50,.80]`；existing 设计 φ_max [.50,.65,.80]，universal 设计 univ_rate [.20,.30,.40]（φ_max=.65 固定）。
- **B（资本收入税）**：`gA × τ_K [0,.25,.50,.75,1.0] × μ_TM`；existing φ_max=.65；universal 子集 univ_rate=.30。
- **C（资本税+公共股权）**：`gA × τ_K [0,.15,.50,.75,1.0] × θ [0,.15,.50,.75,1.0]`，μ_TM=.50；universal 子集 `gA [.30,.60,1.00] × τ [.15,.50,1.0] × θ [.15,.50,1.0] × μ_TM`，univ_rate=.30。

共 **806** 次运行，0 异常；失败/非单调/角点（τ=1、θ=1、τ=θ=0）全部保留在 `outputs/legit_grid.csv` 与 `outputs/failures.csv`（581 行）。

## 2. 合法性门定义（显式，可复算）

记 `Omega_min = min_{t≥1} Ω_t`，`minC = min_t C_t`，`Cmin = q·w·L^S = 0.30`，`coverage_end = tm_recipients_end/LS`；universal 设计另算 `coverage_pop_end = TM_end/(univ_rate·w·LS)`，`coverage_metric` 取人口覆盖率，existing 取人头覆盖率。

- **L1（P4 原社会门）**：`L1_social_pass = not social_crash`。`stress_t = α_s·max(0, Urem_t − tm_recipients_t(1−coverage_omit))/LS`；`social_crash` = stress 连续 `soc_period=10` 期超阈值 0.50。该门**未覆盖未覆盖失业压力之外的消费/融资断裂**。
- **L2（覆盖率门，主口径）**：`L2_coverage_pass = (Omega_min≥1) AND (coverage_metric≥0.80)`。备用阈值 0.90 记 `L2_coverage_pass_90`。
- **L2b（充足性门，附加）**：`L2b_adequacy_pass = L2 AND (现金/受助人 ≥ Cmin)`，即 `cash_per_recip = TM_end/recip_end ≥ Cmin`。人头覆盖率对“发了多少”不敏感，故补此口径。
- **L3（综合门）**：`minC≥Cmin AND Omega_min≥1 AND coverage_metric≥0.80 AND not social_crash AND not debt_crash`。
- **L4（断裂指数，可选敏感性）**：`rupture = max(1−minC/Cmin, stress_peak/thresh−1, 1−coverage_metric)`；`L4_pass_20`：rupture≤0.20（严格），`L4_pass_50`：rupture≤0.50（宽松）。
- **hidden_pressure**：L1 通过但 `minC<Cmin`——社会压力门没看到、却落在现金覆盖人群内部的低于地板消费。

## 3. 账本验收（硬条件）

- `ledger_gap_max` 全网格 = **0.000e+00**（≤1e-8，闭合）。
- `B_gov/Y` 最大 = 0.755（dCap=0.73，93 次触顶即 debt_crash）；`H_debt/Y` 最大 = 0.000（sCap=0，无软债）。
- 无重复记账：tax/equity 模式下 A_t 已含资本税/股权分红/levy，未再单独加入 P4 tax/levy/κY；分解列 `tax_cap_arr/equity_div_arr` 见引擎返回。

## 4. 总体结果（通过比例，全网格 806）

| 门 | 通过数 | 通过率 |
|---|---:|---:|
| L1 社会门 | 806 | 100.0% |
| L2 覆盖率门（0.80） | 435 | 54.0% |
| L2b 充足性门 | 375 | 46.5% |
| L3 综合门 | 225 | 27.9% |
| L4 rupture≤0.20 | 292 | 36.2% |
| L4 rupture≤0.50 | 502 | 62.3% |
| phase2_success（引擎原判据） | 225 | 27.9% |

L3 与引擎 `phase2_success` 逐行一致（225/225，0 行分歧）。

### 4.1 分路 × 设计

| 路线 | 设计 | L1 | L2 | L2b | L3 | L4-20 | L4-50 | hidden_pressure |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A | existing | 1.000 | 0.600 | 0.600 | 0.333 | 0.511 | 0.862 | 0.542 |
| A | universal | 1.000 | 0.667 | 0.400 | 0.067 | 0.111 | 0.333 | 0.907 |
| B | existing | 1.000 | 0.600 | 0.600 | 0.400 | 0.533 | 0.840 | 0.507 |
| B | universal | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.293 | 1.000 |
| C | existing | 1.000 | 0.840 | 0.840 | 0.840 | 0.896 | 0.968 | 0.120 |
| C | universal | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.333 | 1.000 |

中位数：A `Omega_min=1.45, minC=0.177, stress_peak=0.06`；B `0.59, 0.177, 0.06`；C `1.07, 0.307, 0.06`。

### 4.2 失败门分布

`binding_gate`：omega 371（`Omega_min<1`）、econ 210（`minC<Cmin`）、none 225；debt 93 次全部同时 omega 失败，故记在 omega 名下；social/ledger 0 次。

## 5. 换定义是否改变结论？

**会改变，且方向明确：**

1. **L1 → L2 差别最大**：L1（P4 社会崩溃门）100% 通过，完全不反映融资与消费；换成 L2 后只剩 54.0%。若只用 P4 社会门，会把所有融资断裂/消费断裂路径误判为“稳定”。
2. **L2 人头覆盖率在本引擎里不具备区分度**：所有 806 行 `coverage_metric=1.00`（现金按比例发放时，人头覆盖恒为满），L2 实际等价于 Omega 门（L2 通过 435 = Omega≥1 的 435，无一行分歧）。人头口径**识别不出“发得不够”**；加充足性口径 L2b 后降到 375（46.5%）。
3. **L2 → L3**：435 → 225，掉下来的 210 行**全部是 econ 门**（Omega≥1、人头满，但 `minC<Cmin`）。综合门比覆盖率门严格一倍。
4. **L4 阈值敏感**：rupture≤0.20 通过 292，≤0.50 通过 502；阈值取 0.2 还是 0.5，通过率差 21 个百分点。断裂指数应报告双阈值，不能只报一档。
5. **路线排序对定义稳健**：无论哪道门，C（税+股权）> A（κ）≈ B（税）；C existing L3=84.0%，B/A existing 33–40%。B/C 的 universal 子集在所有口径下都为 0。

## 6. 哪些路径“靠现金转移覆盖就能过”，哪些只是把压力藏起来

- **靠覆盖率口径“过关”、实际消费未达地板**：210 行 L2 通过但 L3 失败，全部 econ 门——融资 Ω≥1、人头覆盖满，但人均现金不足、`minC<Cmin`。这 210 行 `hidden_pressure=True`：社会门（stress=0，因为领取者不计入未覆盖）看不到其低于地板的消费。
- **hidden_pressure 总计 535/806（66.4%）**；按设计：existing 41.2%，universal **94.5%**；B/C universal 100%。全民分红在 μ_TM<1 时，人均分红 `univ_rate·w` 经 MPC 折算后低于地板，但领取者仍被计为“已覆盖”，压力被藏在覆盖人群内部。
- **真正“现金转移覆盖即可过”的路径**：仅 L3 通过的 225 行——其中 0 行 hidden_pressure；C existing 105，A existing 75，B existing 30，A universal 15。这些路径同时满足融资覆盖、消费地板、无社会/债务崩溃。
- **债务断裂只出现在 universal 设计**：93 次 debt_crash 全部为全民分红（A 21 / B 33 / C 39）；分红账单 `univ_rate·w·LS` 在 A_t 不足时由赤字/债务垫付，触 `B_gov/Y≤0.73` 上限。B/C universal 的 L2/L3 通过率为 0：不是“藏压力”，而是融资门直接没过。

## 7. 角点与非单调（保留未删）

- **τ_K=1 或 θ=1**：C existing 全部角点通过（Ω_min 2.06–3.14，minC≈0.307）；τ=1 时股权分红=0，A 与 θ 无关；θ=1 时任意 τ 给出 `A=q·cap_inc`，与 spec §3 一致。
- C existing 失败集中在低 τ/θ 角点：`(τ=0,θ=0)` 全失败；`(τ=0,θ=.15)`、`(τ=.15,θ=0)`、`(τ=.15,θ=.15)` 随 gA 上升由 omega/econ 门卡住；无反应上界（flight=0, eta_theta=0）下未见到 θ/τ 越高反而恶化的非单调反转。
- stress_peak>0.50 的 8 行全部位于无融资角点（κ=0 / τ=θ=0），且未连续维持 10 期，`social_crash=0`；stress 峰值最高 0.518。

## 8. 产物清单

- `outputs/legit_grid.csv`：806 行全网格（含失败/角点/非单调），列见 schema + 合法性记录列。
- `outputs/frontier.csv`：按路线/设计/gA/门记录最小通过控制量。
- `outputs/failures.csv`：581 行（L3 失败或 phase2 失败）。
- `figs/fig1_l1l2l3_compare.png`：L1/L2/L2b/L3/L4 分路通过比例对比。
- `figs/fig2_coverage_vs_stress.png`：覆盖率/充足性 vs 压力（含阈值线）。
- `figs/fig3_failure_gate_map.png`：A/B/C 失败门地图（omega/econ/debt/social/ledger/none）。
- `logs/run.log`：运行日志、逐门通过数、账本闭合断言。
- `params.json`：网格、阈值、固定参数、门定义。
- `SHA256SUMS.txt`：脚本/CSV/图/报告/日志哈希。

## 9. 局限

- 本路为无反应上界（flight_tau=flight_theta=0, tax_capture_erosion=0, eta_theta=0, gov_loss=0）；真实资本反应由约束分路 1/2 叠加。
- 人头覆盖率沿用 P4 引擎口径；“充足性”只在 L2b/L4 侧面记录，未改引擎 stress 定义（改引擎需报 bug_report 由 organizer 合并）。
- μ_TM 是消费 MPC 口径，不是政策参数；universal 设计的低通过度部分来自 μ_TM<1 下分红转化不足。

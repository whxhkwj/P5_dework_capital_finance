# P5 Model Specification / 公共预算与账本规范

Version: 2026-12-22 (P5 base v0.1)
Status: shared foundation for all P5 agents. P4/P3 files are read-only.
Engine: `/home/user/p2_work/P5_work_20261222/engine/china_macro_model_p5.py`
P4 baseline snapshot: `/home/user/p2_work/P5_work_20261222/baseline/P4_replication_snapshot/`
P4 hash lock: `/home/user/p2_work/P5_work_20261222/baseline/P4_hash_lock.txt`

## 1. 基准与硬设定

P5 主基准是**彻底去工作化**：
- `sCap = 0` → 国企蓄水池关闭，`ES_t = 0`；
- `trans_share = 1` → 剩余失业全部走现金转移/社会分红，`EW_t = 0`；
- `ration_finance = True`，所有配给进入一般预算；
- P4 的 M4（`trans_share=1` 但 `sCap=.12`）不是 P5 基准，仅作对照。

P5 不改变 P4/P3 原文件；所有实验在 `P5_work_20261222/agents/<agent>/` 的隔离副本或输出目录中运行。

## 2. 变量与资本收入口径

- `Y_t`：市场部门 GDP（P4 `GDP`）。
- `Y^S_t`：国企产出；`Y^{tot}_t = Y_t + Y^S_t`。P5 基准 `sCap=0` 时 `Y^S=0`，`Y^{tot}=Y`。
- `LD_t`：市场劳动就业；`w_t`：实际工资（P4 `w_real`）。
- 资本收入（**税前、含 AI/资本收入**）：
  `cap_inc_t = max(0, Y_t - w_{t-1} * LD_t)`。
  这是 P4 的定义，保留以维持 parity；无劳动极限 `LD_t → 0` 时 `cap_inc_t → Y_t`。
- 自动化任务份额：`a_t = clamp(It_t / Nt_t, 0, 1)`。
- 资本收入捕获/征收率：
  `q_t = clamp( [1 - tax_capture_erosion*(1-tax_replacement)*a_t] * [1 - flight_tau*max(0,tau_K_t-tau_ref) - flight_theta*max(0,theta_use_t-theta_ref)], 0, 1 )`。
  `q_t` 是税前资本收入中实际可进入公共账本的比例；基准 `erosion=0, flight_tau=0, flight_theta=0` → `q_t=1`。
- 公共股权有效份额：`theta_use_t = min(max(theta_t,0), theta_max)`；在 `financing_mode='tax'` 时 `theta_use_t=0`。
- 资本税：`tax_cap_t = tau_K_t * q_t * cap_inc_t`。
- 国有股权分红：`equity_div_t = theta_use_t * (1 - tau_K_t) * q_t * cap_inc_t * (1 - gov_loss*theta_use_t)`。
  说明：`theta_use` 是对**税后资本收入**的公共股权份额；`gov_loss` 是治理/行政效率损失（基准 0）。若采用“税前股权份额”口径，必须在 agent 报告中单列，不得与基准混算。
- AI levy（可选）：`levy_t = ai_levy * a_t * cap_inc_t`，基准 0；若开启，包含在 `A_t` 内。

## 3. 公共索取 `A_t` 的三种口径与禁止重复记账

### A 路：外生 κ（P4 兼容诊断）
`financing_mode = 'kappa'`：
- `A_t = kappa * Y_t`（P4 `approp_rate`）；
- P4 的 `tax[t-1]`、`levy[t-1]` 仍按 P4 进入一般预算；`A_t` 是**额外的**公共索取，不是资本税。
- `Gamma_total_t = tax_{t-1} + levy_{t-1} + A_t + land_t + explicit_room_t + bridge_net_t`。
- 该模式只用于 A 路诊断和 P4 parity；不得把它称为 P5 内生融资结果。

### B 路：资本收入税
`financing_mode = 'tax'`：
- `theta_use = 0`；
- `A_t = tax_cap_t + levy_t`；
- **P4 的 `tax`、`levy` 和 `ration_budget=κY` 全部不再单独加入预算**；`A_t` 是唯一资本融资账户。
- `Gamma_total_t = A_t + land_t + explicit_room_t + bridge_net_t`。

### C 路：资本税 + 国有股权/可征用
`financing_mode = 'equity'`：
- `A_t = tax_cap_t + equity_div_t + levy_t`；
- **同样不再单独加入 P4 的 `tax`、`levy`、`ration_budget`**。
- `Gamma_total_t = A_t + land_t + explicit_room_t + bridge_net_t`。
- `theta=1, tau_K=1` 时 `equity_div=0`，`A_t = q_t cap_inc_t + levy_t`；`q=1` 时 `A_t=Y`（无劳动稳态）。
- `theta=1, tau_K<1` 时 `A_t = [tau_K + (1-tau_K)] q cap_inc + levy = q cap_inc + levy`，与“完全公共索取”等价，但增长抑制/治理成本/合法性不同。

## 4. 预算恒等式与 `Γ_total`

`B_net_t = es_fiscal_t + wW*EW_t + TM_t`（P4 Plan A 净成本账单；P5 基准 `es_fiscal=0, EW=0` → `B_net_t=TM_t`）。

`A_avail_t = A_t + bridge_net_t`（P5 基准无 bridge → `A_avail_t=A_t`）。
`Omega_t = A_avail_t / B_net_t`（`B_net_t<=1e-12` 记 `+inf`）。

`Gamma_total_t = A_t + land_t + explicit_room_t + bridge_net_t`（tax/equity）；kappa 模式见 §3。

财政支出：
`general_spend_t = h_repay_t + es_fiscal_t + wW_t*EW_t + TM_t`。

一般预算资源与债务：
- `base_revenue_t = A_t + land_t + bridge_net_t`（tax/equity）；kappa 模式 `base_revenue_t = tax_{t-1}+levy_{t-1}+land_t+A_t+bridge_net_t`。
- `deficit_t = max(0, general_spend_t - base_revenue_t)`。
- `B_gov_t = B_gov_{t-1}*(1+i_{t-1}) + deficit_t`；`H_debt_t = H_debt_{t-1}*(1+i_soft) + soft_credit_t - h_repay_t`。
- `unfin_gap_t = max(0, general_spend_t - Gamma_total_t)`；要求 `max_{t>=1} unfin_gap_t <= 1e-8`（`ledger_ok`）。
- `explicit_room_t = max(0, (dCap - B_gov_{t-1}*(1+i_{t-1})/Y_t)*Y_t)` 是**新增借款空间**，包含在 `Gamma_total` 中但不包含在 `base_revenue` 中；`deficit` 对应新增债务。
- 财政闭合三查：`unfin_gap≈0`、`B_gov/Y<=dCap`、`H_debt/Y<=hCap`（P5 基准 H=0 当 sCap=0）。

**禁止**：在 tax/equity 模式下同时加入 `tax[t-1]`、`levy[t-1]` 或 `ration_budget`；在 kappa 模式下把 `tax` 当作 `A_t` 的一部分。所有 Agent 的每张主表必须报告 `ledger_gap_max`。

## 5. 去工作化交付与配给合法性

配给设计：
- `existing`：`TM_t = min(phi_t*w*trans_share_t*Urem_t, general_left_t)`；`phi_t=min(phi_max, phi_base+resp*u_{t-d})`（P4 规则）。
- `universal`：全体 `L^S` 得到 flat social dividend `d=univ_rate*w`；`tm_need=univ_rate*w*L^S`；`TM_t=min(tm_need, general_left_t)`；`tm_recipients_t=min(unemployed, L^S*(TM_t/tm_need))`；`EW_t=0`。`univ_rate` 为显式 scenario，不是估计。
- 消费：`Yd_t` 含市场工资、国企/工赈工资、`mu_TM*TM_t*(1-transfer_leakage)` 减利息；`C_t=max(0, Yd_t + net_b/P_t)`。`Cmin = q_C*w*L^S`（P4 基准 0.30）。
- 社会稳定门：`stress_t = alpha_s * max(0, Urem_t - tm_recipients_t*(1-coverage_omit))/L^S`；`social_crash` 为 `stress>stress_thresh` 连续 `soc_period` 期（沿用 P4）。
- `phase2_success`（P5）：`min_{t>=1} Omega_t >= 1` 且 `min_t C_t >= Cmin` 且 `not debt_crash` 且 `not social_crash` 且 `ledger_ok`。不要求 `Urem→0`（去工作化后的配给合法性不等于就业复归）。

## 6. 增长、资本反应与过渡

- `g_eff_t = gG * (1 - eta*tau_K_t - eta_theta*theta_use_t)`；P5 基准 `eta=0.40, eta_theta=0.0`。`g_cum_t = Π_{s=1..t} max(0,1+g_eff_s)`；`Y_t = g_cum_t*(1+gDisp*disp_t)`。常数参数时退化为 P4 `(1+g_eff)^t`。
- 过渡路径：`tau_K_path`、`theta_path`、`sCap_path`、`trans_share_path` 为长度 T 的数组（None=常数）。标准 P5 过渡：`sCap: .12→0`，`tau_K/theta` 从基线到 1；phase-in 长度可为 5/10/20/30 年（T=80 期，1 期=1 年）。
- 资本外逃/投资反应通过 `q_t` 的 `flight_tau/flight_theta` 和 `g_eff` 的 `eta/eta_theta` 进入；无反应理想上界为 `flight_tau=flight_theta=0, eta_theta=0, theta_max=1`。
- `cap_inc` 无劳动极限：`LD_t→0 ⇒ cap_inc_t→Y_t`；无劳动稳态下 `sCap=0`，`Y^{tot}=Y`，`theta=1` 或 `tau_K=1` 且 `q=1` 给出 `A_t=Y`。

## 7. P4/P3 关系

- P4 只作 companion 与基线引擎；P4 的 `κ*(gA,τ)`、M4（含 ES=.12）、P3 C1–C4 不作为 P5 主结果。
- P5 新增参数：`financing_mode, tau_K, theta, theta_max, eta_theta, gov_loss, flight_tau, flight_theta, tau_ref, theta_ref, transfer_design, univ_rate, transfer_leakage, coverage_omit, tau_K_path, theta_path, sCap_path, trans_share_path, approp_rate_path`。其余沿用 P4/P3，见 `P5_work_20261222/engine/china_macro_model_p5.py` 初始化块。

## 8. 账本验收硬条件

每个 Agent 的输出必须包含并断言：
1. `ledger_gap_max <= 1e-8`；
2. `B_gov/Y` 最大值、`H_debt/Y` 最大值与 `dCap/hCap`；
3. `A_t` 与 `tax_cap/equity_div/levy` 的分解，确认没有重复计入；
4. `Omega`、`minC`、`social_crash/debt_crash`、失败门；
5. 运行脚本、参数清单、CSV、日志、SHA256。

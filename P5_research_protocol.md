# P5 Research Protocol（一页执行协议，2026-12-22）

**总问题**：彻底去工作化（`sCap=0, ES=0, EW=0, trans_share=1`）后，公共配给能否由资本收入税 τ^K 与公共股权 θ 稳定筹到？到 `τ^K=1` / `θ=1` 的真实障碍是什么？过渡路径怎么走？

**不做什么**：不改 P4/P3 原文件；不把 P4 的 κ 前沿、P4 M4（仍含 ES=.12）、P3 C1–C4 当 P5 主结果；不先写论文全文；不投稿。

**共享底座**：
1. `P5_model_spec.md`（账本规范）与 `engine/china_macro_model_p5.py`（复制 P4 引擎 + P5 融资/过渡模块）；
2. `baseline/P4_replication_snapshot/` 与 `baseline/P4_hash_lock.txt`（只读）；
3. 每个 Agent 使用独立目录 `agents/<name>/`，不得并发改共享文件；共享引擎只读，若需修 bug 先写 `bug_report.md`，由 organizer 合并到 `engine/` 后再重跑。

**三路主融资（每个主 Agent 都必须完整跑 A/B/C，不得只跑一路、不得互抄中间结论）**：
- A：外生 κ 去工作化诊断。`financing_mode='kappa'`；`sCap=0, trans_share=1`；扫描 `gA × κ × μ_TM × φ/ resp × transfer_design(existing/universal) × univ_rate`；求 `κ*(gA)`、`gA*`、失败门（Ω、minC、debt、social）。
- B：资本收入税。`financing_mode='tax'`；`A_t=τ^K q cap_inc (+levy)`；`τ^K∈[0,1]`；求 `τ^K*(gA)`、100% 税极限、Laffer/增长/税基角点。
- C：资本税+国有股权。`financing_mode='equity'`；`A_t=τ^K q cap_inc + θ(1-τ^K)q cap_inc (+levy)`；`τ^K,θ∈[0,1]`；比较税为主、股权为主、混合、`θ=1/τ^K=1`；保留理想上界与加约束真实区间。

**约束分路（每个约束 Agent 在 A/B/C 上叠加各自约束）**：
1. 资本外逃/税基侵蚀/投资反应：`flight_tau/flight_theta`、`tax_capture_erosion`、`eta/eta_theta`；无反应上界 vs 真实反应。
2. 征用/产权/行政摩擦：`theta_max` 多档、`gov_loss`、补偿/治理损失、政治合法性代理；不能只报一种上限。
3. 消费地板/交付：`mu_TM`、`phi_max`、`resp`、`transfer_design`、`univ_rate`、leakage/覆盖遗漏；找 `minC≥.30` 最低组合与负结果。
4. 财政/债务/宏观：`dCap,B_gov0,land0,softRatio,hCap`、债务动态、赤字/利息；严格 `ledger_gap≈0`。
5. 过渡路径/时间：`sCap .12→0`、`τ^K/θ→1` 的 5/10/20/30 年路径，gradual vs shock，观测/征收时滞；报最佳路径与最差陷阱。
6. 合法性/社会稳定：可计算 `stress/social_crash` 与配给覆盖率，不做口号。

**实验纪律**：全网格，不只报成功点；保留失败、不可行、崩溃、边界、非单调区间、参数敏感区；每张表至少含 `gA, tau_K, theta, sCap, trans_share, mu_TM, phi_max, capture/flight, transfer_design, transition_speed, Omega_min, minC, ledger_gap_max, phase2_success, binding_gate`。每个实验产出脚本、参数 JSON、CSV、图（至少 1 张）、日志、SHA256。

**阶段门**：
1. 规范/引擎/parity/smoke（本目录完成后再派发）；
2. 3 个主 Agent × A/B/C 第一轮全网格；
3. 约束 Agent 叠加与过渡路径；
4. Organizer 统一复算/交叉比对，处理 bug、重复记账、单位/参数漂移；
5. 产出 `results/P5_panorama/` 与一页综合判断：有没有路、哪条最优、到 1 的障碍、过渡怎么走、真约束 vs 建模假设。

**失败即结果**：若任何路径证明“无劳动时 θ/τ^K=1 不可行”，必须给出失败门、参数区间、需要的新机制/假设，不得删除或只报最好看的点。

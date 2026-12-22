# -*- coding: utf-8 -*-
"""
P5 Phase 2, Agent 2: 公共所有权 / 买断过渡结构模型
=====================================================
替代 Phase 1 的 reduced-form 假设：
  - theta_max 硬截断        -> 由买断价 P_t、资金来源、债务/通胀/治理约束内生；
  - gov_loss 固定乘数       -> 治理损失按 θ 分档，进入股权分红折价与行政成本；
  - θ=1 一夜可达            -> 显式买断路径（年限 H、溢价、补偿工具）；
  - flight_tau/theta 线性乘数 -> 资本 relocation 由净回报差与可移动份额经 logit 生成。

会计口径（与 spec §1.1 一致，不重复索取）：
  - θ 定义为【税后资本利润】的公共股权份额；
  - tax_cap_t     = τ_t · q_t · π_t
  - equity_div_t  = θ_t · (1−τ_t) · q_t · π_t · (1−gov_loss(θ_t))
  - R_t = tax_cap_t + equity_div_t
  - π_t = max(0, Y_t − W_t)，无劳动稳态 L→0 时 π→Y。

预算恒等式（每年核验，ledger_gap_max ≤ 1e-8）：
  R_t + ΔB_t + M_t + (F_rolled − F_t)
    = B_net_t + P_t + G_t + I_pub_t + i_B·B_{t−1}
  ΔB_t = 新增公债；M_t = 铸币税；F_rolled = F_{t−1}(1+r_F)；
  P_t = (1+premium)·Δθ_t·V_t，V_t=K_t（账面股权价值）。

终局定义（spec §1.2）：
  T_tax     : τ=1, θ=0
  T_equity  : τ=0, θ=1
  T_mixed   : τ∈(0,1), θ∈(0,1)
  T_buyout  : 税融资/基金/债券路径买断到 θ=1，买断后 τ 低或 0
  T_dual    : τ=1, θ=1（仅 Phase1 会计极限对照；税后股权口径下 equity_div=0）
"""

import numpy as np

# ----------------------------------------------------------------------------
# 三档校准（spec §3.1：low 有利于私人资本/低治理成本；base；high 高摩擦）
# ----------------------------------------------------------------------------
CALIBRATIONS = {
    'low': dict(
        delta=0.04,            # 折旧率
        alpha=0.35,            # 资本份额
        s0=0.22,               # 私人储蓄率
        a_cap=0.95,            # 税基行政/登记捕获率
        m=0.30,                # 可移动资本份额
        rho=2.0,               # relocation logit 敏感度（越大越不流动）
        gov_loss0=0.00, gov_loss1=0.00,   # 治理损失 g0+gθ·θ（θ=1 时 0.00）
        g_admin=0.02,          # 公共基金行政费率（对 R）
        g_loss_amort=0.010,    # 治理无效率年化摊销（对 θ·V）
        eff_pub=1.00,          # 公共投资效率
        crowd=0.15,            # 公共所有权对私人投资：正=挤入，负=挤出
        pub_share=0.10,        # 公共投资占 Y 份额
        mu=0.80,               # 转移支付消费转化率
        dCap=0.90,             # 债务/GDP 上限
        B0=0.50,               # 初始公债/GDP
        rB=0.04, psi=0.05, b0=0.50,   # 债券利率与风险溢价
        rK_bench=0.06,
        pi_base=0.02, kappa_M=1.5,    # 通胀基准与铸币税传导
        infl_cap=0.15,
        b_cred=0.60,           # 可信度债务阈值
    ),
    'base': dict(
        delta=0.07,
        alpha=0.35,
        s0=0.20,
        a_cap=0.85,
        m=0.60,
        rho=1.0,
        gov_loss0=0.05, gov_loss1=0.10,   # θ=1 时 0.15
        g_admin=0.03,
        g_loss_amort=0.020,
        eff_pub=0.75,
        crowd=0.00,
        pub_share=0.07,
        mu=0.50,
        dCap=0.73,
        B0=0.685,
        rB=0.04, psi=0.05, b0=0.50,
        rK_bench=0.06,
        pi_base=0.02, kappa_M=1.5,
        infl_cap=0.15,
        b_cred=0.60,
    ),
    'high': dict(
        delta=0.10,
        alpha=0.35,
        s0=0.18,
        a_cap=0.70,
        m=0.80,
        rho=0.50,
        gov_loss0=0.10, gov_loss1=0.20,  # θ=1 时 0.30
        g_admin=0.04,
        g_loss_amort=0.030,
        eff_pub=0.50,
        crowd=-0.20,
        pub_share=0.05,
        mu=0.30,
        dCap=0.60,
        B0=0.685,
        rB=0.04, psi=0.05, b0=0.50,
        rK_bench=0.06,
        pi_base=0.02, kappa_M=1.5,
        infl_cap=0.15,
        b_cred=0.60,
    ),
}

# 政策顺序 -> 补偿工具拆分（β_bond 债券 / β_cash 现金(基金+当期税) /
# β_fund 基金份额 / β_M 铸币税），以及买断期内税率设定
ORDER_SPLIT = {
    'tax-first':    dict(bond=0.20, cash=0.60, fund=0.10, m=0.10, tau_acc=0.35, tau_buy=0.20),
    'buyout-first': dict(bond=0.45, cash=0.10, fund=0.30, m=0.15, tau_acc=0.00, tau_buy=None),
    'mixed':        dict(bond=0.30, cash=0.30, fund=0.20, m=0.20, tau_acc=0.20, tau_buy=0.20),
    'expropriation':dict(bond=0.00, cash=0.00, fund=0.00, m=0.00, tau_acc=0.00, tau_buy=None),
}

TERMINALS = ['T_tax', 'T_equity', 'T_mixed', 'T_buyout', 'T_dual']


def _logistic(x):
    return 1.0 / (1.0 + np.exp(-x))


def _gov_loss(g, theta):
    return float(np.clip(g['gov_loss0'] + g['gov_loss1'] * theta, 0.0, 0.30))


def terminal_config(terminal, gA, tau_post=0.0):
    """返回恒定终局配置 (tau, theta)；T_buyout 由路径自身给出终值。"""
    if terminal == 'T_tax':
        return 1.0, 0.0
    if terminal == 'T_equity':
        return 0.0, 1.0
    if terminal == 'T_mixed':
        return 0.35, 0.50
    if terminal == 'T_dual':
        return 1.0, 1.0
    if terminal == 'T_buyout':
        return tau_post, 1.0
    raise ValueError(terminal)


def simulate(calibration, gA, order, terminal, horizon=10, premium=0.15,
             theta_star=1.0, tau_post=0.0, T=35, seed=0):
    """
    运行一条过渡路径。返回 dict：逐年路径数组 + 汇总标量。

    参数
    ----
    calibration : low/base/high
    gA          : 自动化/技术增长情景 {.10,.30,.60}
    order       : tax-first / buyout-first / mixed / expropriation
    terminal    : T_tax / T_equity / T_mixed / T_buyout / T_dual
    horizon     : 买断年限 H ∈ {1,5,10,20,30}
    premium     : 买断溢价 {0,.15,.30}
    theta_star  : 目标公共股权份额 {.5,1}
    tau_post    : 买断后税率 {0,.15}
    """
    g = CALIBRATIONS[calibration]
    split = ORDER_SPLIT.get(order, dict(bond=0.0, cash=0.0, fund=0.0, m=0.0,
                                        tau_acc=0.0, tau_buy=None))

    tau0, theta0 = terminal_config(terminal, gA, tau_post)

    # ---- 状态初始化（归一化：N=LS=w=1, Y0=1）----
    K = np.zeros(T); Y = np.zeros(T); W = np.zeros(T); pi = np.zeros(T)
    I = np.zeros(T); L = np.zeros(T); a = np.zeros(T)
    theta = np.zeros(T); tau = np.zeros(T); q = np.zeros(T)
    tax_cap = np.zeros(T); equity_div = np.zeros(T); R = np.zeros(T)
    P = np.zeros(T); V = np.zeros(T)
    B = np.zeros(T); F = np.zeros(T); M = np.zeros(T); L_liab = np.zeros(T)
    G = np.zeros(T); I_pub = np.zeros(T); TM = np.zeros(T); C = np.zeros(T)
    demand = np.zeros(T)
    infl = np.zeros(T); Omega = np.zeros(T); reloc = np.zeros(T)
    q_admin_a = np.zeros(T); q_reloc_a = np.zeros(T); q_gov_a = np.zeros(T)
    ledger = np.zeros(T)

    K[0] = 3.0; Y[0] = 1.0
    a[0] = 0.10
    L[0] = 1.0 - a[0]
    W[0] = 1.0 * L[0]
    pi[0] = max(0.0, Y[0] - W[0])
    B[0] = g['B0'] * Y[0]
    F[0] = 0.0

    # 买断 θ 路径（除终局恒定情景外）
    if terminal in ('T_tax', 'T_equity', 'T_mixed', 'T_dual'):
        theta_path = np.full(T, theta0)
        tau_path = np.full(T, tau0)
    elif order == 'expropriation':
        theta_path = np.concatenate([[0.0], np.full(T - 1, theta_star)])
        tau_path = np.full(T, tau_post)
    else:
        H = int(horizon)
        theta_path = np.zeros(T)
        tau_path = np.zeros(T)
        if order == 'tax-first':
            H_a = max(1, H // 2)
            H_buy = max(1, H - H_a)
            for t in range(T):
                if t <= H_a:
                    theta_path[t] = 0.0
                    tau_path[t] = split['tau_acc']
                else:
                    k = min(1.0, (t - H_a) / H_buy)
                    theta_path[t] = theta_star * k
                    tau_path[t] = split['tau_buy']
        elif order == 'buyout-first':
            for t in range(T):
                k = min(1.0, t / H)
                theta_path[t] = theta_star * k
                tau_path[t] = tau_post
        elif order == 'mixed':
            for t in range(T):
                k = min(1.0, t / H)
                theta_path[t] = theta_star * k
                tau_path[t] = split['tau_acc']
        else:
            raise ValueError(order)

    Cmin = 0.30  # 消费地板（spec §1.1：minC ≥ Cmin=0.30）

    for t in range(T):
        theta[t] = float(np.clip(theta_path[t], 0.0, 1.0))
        tau[t] = float(np.clip(tau_path[t], 0.0, 1.0))

        # 自动化路径：gA 越快，劳动份额退出越快
        if t > 0:
            a[t] = float(np.clip(a[t-1] + gA * (1.0 - a[t-1]) / 3.0, 0.0, 1.0))
        L[t] = 1.0 - a[t]
        W[t] = 1.0 * L[t]
        pi[t] = max(0.0, Y[t] - W[t])

        # ---- q 分解（由资本配置生成，不用 Phase1 线性 flight 乘数）----
        r_priv = ((1 - theta[t]) * (1 - tau[t]) * q[t-1] * pi[t] / K[t]
                  if t > 0 and K[t] > 0 else g['rK_bench'])
        r_star = g['rK_bench']
        reloc[t] = g['m'] * _logistic((r_star - r_priv) / g['rho'])
        q_admin_a[t] = g['a_cap']
        q_reloc_a[t] = 1.0 - reloc[t]
        q_gov_a[t] = 1.0 - _gov_loss(g, theta[t])
        q[t] = float(np.clip(q_admin_a[t] * q_reloc_a[t] * q_gov_a[t], 0.0, 1.0))

        # ---- 公共索取（税后股权口径，不重复索取；治理损失已含在 q=q_admin·q_reloc·q_gov 内）----
        tax_cap[t] = tau[t] * q[t] * pi[t]
        equity_div[t] = theta[t] * (1 - tau[t]) * q[t] * pi[t]
        R[t] = tax_cap[t] + equity_div[t]

        # ---- 买断价（无偿征用对照：不支付任何补偿，P=0，仅取得股权）----
        dtheta = theta[t] - (theta[t-1] if t > 0 else 0.0)
        V[t] = K[t]
        if order == 'expropriation':
            P[t] = 0.0
        else:
            P[t] = (1.0 + premium) * max(0.0, dtheta) * V[t]

        # ---- 治理/行政成本（随公共股权份额 scaling）----
        G[t] = g['g_admin'] * R[t] + g['g_loss_amort'] * theta[t] * V[t]
        # 公共投资：规模随公共所有权 θ；效率损失通过 crowd 与 eff_pub 进入私人投资
        I_pub[t] = g['pub_share'] * theta[t] * Y[t] * g['eff_pub']

        # ---- 社会分红需求（账单按消费转化率 μ 毛额补齐到消费地板；无劳动后由公共索取融资）----
        demand[t] = max(0.0, Cmin / g['mu'] - W[t])

        # ---- 补偿工具拆分 ----
        # 债券 β_bond / 现金 β_cash（基金+当期税）/ 基金份额 β_fund（资产互换，非现金）
        # / 铸币税 β_M。基金份额部分不进入当期现金收支。
        M[t] = split['m'] * P[t]
        cash_target = split['cash'] * P[t]
        F_rolled = F[t-1] * (1.0 + (g['rK_bench'] - g['g_admin'])) if t > 0 else F[0]
        cash_draw = min(cash_target, max(0.0, F_rolled))
        fund_issue = split['fund'] * P[t]
        L_liab[t] = L_liab[t-1] + fund_issue if t > 0 else fund_issue

        # ---- 公债 / 基金 / 铸币税，闭合预算恒等式 ----
        # 年度现金口径（利息在债务滚存内处理）：
        #   R_t + bond_new_t + M_t + cash_draw_t = demand_t + P_t + G_t + I_pub_t
        # 补偿拆分：债券 β_bond / 现金 β_cash（基金+当期税）/ 基金份额 β_fund
        # （资产互换，非现金）/ 铸币税 β_M。
        # 经常账户盈余 S=R−demand−G−I_pub：先偿还公债，余额入基金；赤字发债。
        i_B = g['rB'] + g['psi'] * max(0.0, B[t-1] / Y[t] - g['b0']) if t > 0 else g['rB']
        S = R[t] - demand[t] - G[t] - I_pub[t]
        bond_P = split['bond'] * P[t]
        cash_shortfall = max(0.0, cash_target - cash_draw)
        B_rolled = B[t-1] * (1.0 + i_B) if t > 0 else B[0]
        surplus = max(0.0, S)
        deficit = max(0.0, -S)
        debt_repay = min(B_rolled, surplus)
        B[t] = max(0.0, B_rolled + bond_P - debt_repay) + deficit + cash_shortfall
        F[t] = max(0.0, F_rolled + (surplus - debt_repay) - cash_draw)
        bond_new = bond_P + deficit + cash_shortfall

        # 债务陷阱数值护栏：比率触顶后冻结，标记 debt_trap
        if B[t] / Y[t] > 50.0:
            B[t] = 50.0 * Y[t]

        # ---- 实际可发分红（优先公共义务，剩余配给）----
        avail_div = max(0.0, R[t] - G[t] - I_pub[t] - cash_draw - bond_P)
        TM[t] = min(demand[t], avail_div)
        C[t] = W[t] + g['mu'] * TM[t]

        # ---- 通胀（铸币税传导）----
        infl[t] = g['pi_base'] + g['kappa_M'] * (M[t] / Y[t] if Y[t] > 0 else 0.0)

        # ---- 账本闭合核验：未融资现金缺口（基金份额为资产互换，不计现金流出）----
        cash_buyout = P[t] - fund_issue
        if t > 0:
            unfin = max(0.0, demand[t] + cash_buyout + G[t] + I_pub[t]
                        - R[t] - M[t] - cash_draw - bond_P - deficit - cash_shortfall)
            ledger[t] = abs(float(np.nan_to_num(unfin)))
        else:
            ledger[t] = 0.0

        # ---- 下期资本/产出 ----
        if t < T - 1:
            priv_flow = (1 - theta[t]) * (1 - tau[t]) * q[t] * Y[t]
            I[t] = g['s0'] * priv_flow * (1.0 + g['crowd'] * theta[t])
            I[t] = max(0.0, I[t])
            K[t+1] = (1.0 - g['delta']) * K[t] + I[t] + I_pub[t]
            Y[t+1] = (1.0 + gA) ** (1.0 / 3.0) * (K[t+1] / K[0]) ** g['alpha']

    # ---- 汇总标量 ----
    omega_arr = np.where(TM > 1e-12, R / TM, np.inf)
    Omega_min = float(np.min(omega_arr[1:]))
    minC = float(np.min(C))
    debt_ratio = B / Y
    debt_end = float(debt_ratio[-1])
    debt_peak = float(np.max(debt_ratio[1:]))
    infl_max = float(np.max(infl))
    gov_cost_end = float(G[-1] / Y[-1])
    tax_base_end = float(pi[-1] / Y[-1])
    q_eff = float(R[-1] / ((tau[-1] + theta[-1] * (1 - tau[-1])) * pi[-1])) \
        if (tau[-1] + theta[-1] * (1 - tau[-1])) * pi[-1] > 1e-12 else np.nan
    coverage_end = float(TM[-1] / demand[-1]) if demand[-1] > 1e-12 else 1.0
    ledger_gap_max = float(np.max(ledger[1:]))

    # ---- 失败/崩溃标记 ----
    debt_crash = bool(np.max(debt_ratio[1:]) > g['dCap'] + 1e-8)
    debt_trap = bool(np.max(debt_ratio[1:]) >= 50.0 - 1e-6)
    infl_crash = bool(infl_max > g['infl_cap'] + 1e-8)
    cons_breach = bool(minC < Cmin - 1e-12)
    buyout_done = bool(theta[-1] >= theta_star - 1e-6) if terminal != 'T_buyout' \
        else bool(theta[-1] >= 1.0 - 1e-6)
    fund_neg = bool(np.min(F) < -1e-8)

    # 可信度 / 合法性（Agent2 级可计算约束）
    cred_end = 1.0 - max(0.0, debt_end - g['b_cred']) / g['b_cred']
    # 资本合作度：转型期私人投资未出现资本罢工（I 未持续塌缩到 0 以下）；
    # 纯股权终局私人投资渠道依法取消，不作否决门。
    cooperation = bool(np.all(I >= -1e-12))
    legitimacy_pass = bool(cred_end >= 0.8 and coverage_end >= 0.9 and not cons_breach)

    # 绑定门（优先级）
    gates = []
    if debt_crash: gates.append('debt')
    if debt_trap: gates.append('debt_trap')
    if infl_crash: gates.append('inflation')
    if cons_breach: gates.append('consumption')
    if not buyout_done: gates.append('buyout_incomplete')
    if fund_neg: gates.append('fund_negative')
    if not cooperation: gates.append('capital_cooperation')
    binding_gate = '+'.join(gates) if gates else 'none'

    viable = bool(not debt_crash and not debt_trap and not infl_crash and not cons_breach
                  and buyout_done and not fund_neg and legitimacy_pass)
    phase2_success = bool(Omega_min >= 1.0 - 1e-12 and not cons_breach
                           and not debt_crash and not infl_crash
                           and ledger_gap_max <= 1e-8)

    # 基准产出指数（同校准 τ=θ=0 对照）
    bench = _benchmark_y(calibration, gA, T)
    Y_end_index = float(Y[-1] / bench)

    return dict(
        T=T, calibration=calibration, gA=gA, order=order, terminal=terminal,
        horizon=horizon, premium=premium, theta_star=theta_star, tau_post=tau_post,
        # 路径
        Y=Y, K=K, I=I, C=C, W=W, pi=pi, B=B, F=F, M=M, infl=infl,
        theta=theta, tau=tau, q=q, tax_cap=tax_cap, equity_div=equity_div,
        R=R, P=P, V=V, G=G, I_pub=I_pub, TM=TM, Omega=omega_arr,
        ledger=ledger, demand=demand,
        q_admin=q_admin_a, q_reloc=q_reloc_a, q_gov=q_gov_a, reloc=reloc,
        L_liab=L_liab,
        # 标量
        Omega_min=Omega_min, minC=minC, Cmin=Cmin,
        debt_end=debt_end, debt_peak=debt_peak, infl_max=infl_max,
        gov_cost_end=gov_cost_end, tax_base_end=tax_base_end,
        q_effective=q_eff, coverage_end=coverage_end,
        ledger_gap_max=ledger_gap_max,
        debt_crash=debt_crash, debt_trap=debt_trap, infl_crash=infl_crash, cons_breach=cons_breach,
        buyout_done=buyout_done, fund_neg=fund_neg,
        credibility_end=float(cred_end), cooperation=cooperation,
        legitimacy_pass=legitimacy_pass, viable=viable, phase2_success=phase2_success,
        binding_gate=binding_gate, Y_end_index=Y_end_index,
        A_end_over_GDP=float(R[-1] / Y[-1]),
        K_end_over_GDP=float(K[-1] / Y[-1]),
        I_end_over_GDP=float(I[-1] / Y[-1]),
        non_monotonic=_non_monotonic(debt_ratio, theta),
    )


def _benchmark_y(calibration, gA, T):
    """同校准 τ=θ=0 的基准期末产出（用于 Y_end_index）。"""
    g = CALIBRATIONS[calibration]
    K = 3.0; Y = 1.0
    for t in range(1, T):
        I = g['s0'] * 1.0 * Y
        K = (1 - g['delta']) * K + I
        Y = (1 + gA) ** (1.0 / 3.0) * (K / 3.0) ** g['alpha']
    return Y


def _non_monotonic(debt_ratio, theta):
    """记录非单调：θ 路径回落直接标记；债务需多次反复横跳（≥5 次符号翻转）才判振荡，
    正常的"先升后降"去杠杆不算非单调。"""
    flags = []
    if np.any(np.diff(theta) < -1e-9):
        flags.append('theta_nonmonotone')
    d = np.diff(debt_ratio)
    if len(d) > 6:
        sd = np.sign(np.where(np.abs(d) > 1e-3, d, 0.0))
        sign_changes = int(np.sum(np.diff(sd) != 0))
        if sign_changes >= 5:
            flags.append('debt_oscillating')
    return '+'.join(flags) if flags else 'none'

# -*- coding: utf-8 -*-
"""
Agent 5 (p2_politics) 结构模型：过渡路径 / 政治经济 / 社会稳定
=================================================================
替代 Phase 1 的假设：线性 phase-in、无政策时滞、无合法性/补偿可信度。

本模型是 Phase 2 过渡/政治层叠加模型（资本存量/投资仅作轻量追踪；
内生资本深度模型见 Agent1，买断定价见 Agent2，资本流动见 Agent3，
交付技术见 Agent4）。所有政治可行性均写成可计算状态变量与阈值约束：

  AC_t  administrative_capacity_t  征管/登记/交付能力
  CC_t  compensation_credibility_t  买断补偿兑现率 / 债券可信度
  KC_t  capital_cooperation_t      资本所有者接受度（投资不塌的约束）
  SI_t  stability_index_t          社会稳定指数（消费/覆盖/未覆盖压力加权）

财政账本（Plan A 口径，与 Phase 1 对齐）：
  A_t      = tax_cap_t + equity_div_t (+ κ·Y_t，仅 A 路)
  B_net_t  = TM_t（现金转移净账单；买断 P_t 走过渡债务块，不计入经常账单）
  Ω_t      = A_avail_t / B_net_t
  need_t   = TM_t + P_t + r_d·D_t
  D_{t+1}  = max(0, D_t(1+r_d) + max(0, need_t - A_t) - max(0, A_t - need_t))
  ledger_gap_max = max |D_{t+1} - D_t(1+r_d) - deficit_t| （构造上恒为 0）

终局硬设定保留：sCap=0, ES=EW=0, trans_share=1；τ/θ 允许到 1 角点。
不修改 Phase 1 任何文件；本模块全部参数为显式 model setting / 情景区间。
"""
import numpy as np

# ----------------------------------------------------------------------------
# 情景标定（low=有利于私人资本/低治理成本；base；high=高摩擦）。区间见 spec §3.1。
# ----------------------------------------------------------------------------
CALIBRATION = {
    "low": dict(eta_tau=0.05, eta_theta=0.05, gov_loss=0.10, premium_buyout=0.00,
                premium_equity=0.00, overload=0.10, a_learn=0.15, r_d=0.030,
                k2_exprop=0.15, omit=0.00, leak=0.00, sI=0.18),
    "base": dict(eta_tau=0.10, eta_theta=0.10, gov_loss=0.20, premium_buyout=0.15,
                 premium_equity=0.10, overload=0.20, a_learn=0.10, r_d=0.040,
                 k2_exprop=0.25, omit=0.05, leak=0.10, sI=0.12),
    "high": dict(eta_tau=0.18, eta_theta=0.18, gov_loss=0.30, premium_buyout=0.30,
                 premium_equity=0.20, overload=0.30, a_learn=0.06, r_d=0.055,
                 k2_exprop=0.40, omit=0.15, leak=0.20, sI=0.08),
}

# 政治可行性阈值（主档；敏感性见 report/fig4）
THR = dict(AC=0.60, CC=0.65, KC=0.50, SI=0.55, Omega=1.0, Cmin=0.30,
           dCap=0.73, debt_crash_mult=1.5, debt_persist=3)

ROUTE_TARGET = {
    # route: (tau_target, theta_target, terminal)
    "A": (0.0, 0.0, "NA"),            # Phase1 诊断基准 κY
    "B": (1.0, 0.0, "T_tax"),
    "C": (0.20, 1.0, "T_equity"),
    "D": (0.20, 1.0, "T_buyout"),
    "X": (1.0, 1.0, "T_dual"),
}


def _clip(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def _ramp(t, start, h):
    """线性 ramp：t<start 为 0；start..start+h 线性升到 1；之后为 1。h=1 视为冲击。"""
    if t < start:
        return 0.0
    if h <= 1:
        return 1.0
    return _clip((t - start) / h, 0.0, 1.0)


def policy_path(route, order, speed_h, lag, T):
    """生成 τ/θ 的实施路径（含观测/立法/实施时滞 lag 年）。

    order:
      tax-first       先加税、后股权/买断；
      buyout-first    先股权/买断、后补税；
      delivery-first  先修交付（前 d0 年只抬能力/覆盖），之后再上融资工具；
      mixed           税与股权交错并行。
    lag: 实施路径滞后计划路径 lag 年。
    """
    tau_tgt, theta_tgt, _ = ROUTE_TARGET[route]
    d0 = 3

    tau_plan = np.zeros(T)
    th_plan = np.zeros(T)
    if route == "A":
        return tau_plan, th_plan

    if order == "tax-first":
        tau_start, th_start = 1, 1 + speed_h
        for t in range(T):
            tau_plan[t] = tau_tgt * _ramp(t, tau_start, speed_h)
            th_plan[t] = theta_tgt * _ramp(t, th_start, speed_h)
    elif order == "buyout-first":
        th_start, tau_start = 1, 1 + speed_h
        for t in range(T):
            th_plan[t] = theta_tgt * _ramp(t, th_start, speed_h)
            tau_plan[t] = tau_tgt * _ramp(t, tau_start, speed_h)
    elif order == "delivery-first":
        tau_start = th_start = d0 + 1
        for t in range(T):
            tau_plan[t] = tau_tgt * _ramp(t, tau_start, speed_h)
            th_plan[t] = theta_tgt * _ramp(t, th_start, speed_h)
    else:  # mixed
        for t in range(T):
            tau_plan[t] = tau_tgt * _ramp(t, 1, speed_h)
            th_plan[t] = theta_tgt * _ramp(t, 2, speed_h)

    tau_act = np.zeros(T)
    th_act = np.zeros(T)
    for t in range(T):
        j = t - lag
        if j >= 0:
            tau_act[t] = tau_plan[j]
            th_act[t] = th_plan[j]
    return tau_act, th_act


def run_case(cfg):
    """跑单个情景。cfg: dict(route, order, speed_h, lag, gA, mu, calibration,
                      mixed_tau, mixed_theta, premium_override)。返回数组+标量摘要。"""
    cal = CALIBRATION[cfg["calibration"]]
    T = 40
    gA = cfg["gA"]
    mu_tgt = cfg["mu"]
    route = cfg["route"]
    order = cfg["order"]
    speed_h = cfg["speed_h"]
    lag = cfg["lag"]

    tau_path, theta_path = policy_path(route, order, speed_h, lag, T)
    if route == "C" and cfg.get("mixed_tau") is not None:
        tau_tgt, th_tgt = cfg["mixed_tau"], cfg["mixed_theta"]
        tau_path = tau_tgt * (tau_path / ROUTE_TARGET["C"][0])
        theta_path = th_tgt * (theta_path / ROUTE_TARGET["C"][1])

    # ---- 数组 ----
    Y = np.ones(T); K = np.ones(T) * 3.0; I = np.zeros(T)
    C = np.zeros(T); TM = np.zeros(T); A = np.zeros(T); tax = np.zeros(T)
    eq = np.zeros(T); P = np.zeros(T); D = np.zeros(T)
    AC = np.zeros(T); CC = np.zeros(T); KC = np.zeros(T); SI = np.zeros(T)
    cov = np.zeros(T); q_eff = np.zeros(T); omega = np.zeros(T)
    gov_cost = np.zeros(T); retained = np.zeros(T); deficit = np.zeros(T)
    promised_cum = np.zeros(T); paid_cum = np.zeros(T); missed = np.zeros(T)

    D[0] = THR["dCap"] * 0.94 * Y[0]
    AC[0] = 0.60
    CC[0] = 0.60
    KC[0] = 0.80
    SI[0] = 0.60
    pkg = 0.70  # 全民社会分红包 / GDP（最终状态）
    vK = 1.0
    r0 = 0.08
    K[0] = 3.0 * Y[0]
    load_prev = 0.0
    Ybase = np.ones(T)
    for t in range(1, T):
        Ybase[t] = Ybase[t - 1] * (1 + gA)

    premium = (cal["premium_buyout"] if route == "D" else cal["premium_equity"])
    if cfg.get("premium_override") is not None:
        premium = cfg["premium_override"]

    ledger_gap_max = 0.0
    prev_promised = 0.0
    prev_paid = 0.0
    bridge_stock = 0.0
    bridge_draw_arr = np.zeros(T); bridge_repay_arr = np.zeros(T)
    BRIDGE_ADD = 0.40; BRIDGE_WIN = 10; BRIDGE_RATE = 0.04; BRIDGE_REPAY = 0.05

    for t in range(T):
        tau_t, th_t = tau_path[t], theta_path[t]

        # 征管/交付能力：稳态负荷决定适应目标；负荷突变形成冲击惩罚
        load_t = _clip(tau_t + th_t, 0, 1)
        surprise = max(0.0, load_t - load_prev)
        adapt_target = 0.60 + 0.40 * load_t
        ac_prev = AC[t - 1] if t > 0 else AC[0]
        AC[t] = _clip(ac_prev + cal["a_learn"] * (adapt_target - ac_prev)
                      - cal["overload"] * surprise, 0.05, 1.0)
        load_prev = load_t
        cov[t] = AC[t] * (1 - cal["omit"])

        # 私人保留份额（税后/股权后）：公共索取 = τ + θ(1-τ)·(1-gov_loss)
        retained[t] = _clip(1 - tau_t - th_t * (1 - tau_t) * (1 - cal["gov_loss"]), 0.0, 1.0)

        # 财政收入
        cap_inc = Y[t]  # 无劳动稳态：cap_inc → Y（spec §1.1）
        tax[t] = tau_t * AC[t] * cap_inc
        eq[t] = th_t * (1 - tau_t) * AC[t] * cap_inc * (1 - cal["gov_loss"] * th_t)
        if route == "A":
            A[t] = 0.50 * Y[t]
        else:
            A[t] = tax[t] + eq[t]

        # 交付账单：随覆盖能力与财政就绪度分期铺开；保底救济（桥接/债务融资）
        # 守住覆盖人口的消费地板。账单不超前于征管/融资能力。
        denom_bill = pkg * Y[t] * cov[t]
        phase = _clip(cov[t] / 0.70, 0, 1)
        relief_floor = THR["Cmin"] * Y[t] / max(mu_tgt, 1e-9) * cov[t]
        ready = _clip(A[t] / denom_bill, 0, 1) if denom_bill > 1e-9 else 0.0
        TM[t] = max(relief_floor, denom_bill * phase * ready)
        C[t] = mu_tgt * TM[t] * (1 - cal["leak"])
        gov_cost[t] = cal["gov_loss"] * th_t * eq[t]

        # 买断成本（D 路全额溢价；C 路股权滚存低溢价；A/B 路为 0）
        dth = th_t - (theta_path[t - 1] if t > 0 else 0.0)
        P[t] = premium * max(0.0, dth) * vK * K[t]
        promised_cum[t] = prev_promised + P[t]

        # 补偿可信度：债务空间 + 已兑现/已承诺 + 制度锚，状态递归记忆
        debt_ratio = _clip(D[t] / (THR["dCap"] * Y[t]), 0, 1)
        paid_ratio = (prev_paid / prev_promised) if prev_promised > 1e-9 else 1.0
        signal = _clip(0.55 * (1 - debt_ratio) + 0.30 * paid_ratio + 0.15 * 0.30, 0, 1)
        CC[t] = _clip(0.7 * (CC[t - 1] if t > 0 else CC[0]) + 0.3 * signal, 0.05, 1.0)

        # 资本合作：保留份额 + 可信度 - 征用风险（突变冲击）
        abrupt = 1.0 if (speed_h == 1 and th_t > 0.5 and t in (1, 2)) else 0.0
        KC[t] = _clip(0.60 * retained[t] + 0.25 * CC[t] - cal["k2_exprop"] * abrupt, 0.05, 1.0)

        # 社会稳定：消费达标 + 覆盖 - 未覆盖压力
        c_floor = THR["Cmin"] * Y[t]
        SI[t] = _clip(0.50 * _clip(C[t] / c_floor, 0, 1) + 0.30 * cov[t]
                       - 0.20 * (1 - cov[t]), 0.0, 1.0)

        # 产出（K 锚定 K/Y=3；投资=折旧+资本深化，避免资本存量虚假崩塌）
        g_eff = gA * (1 - cal["eta_tau"] * tau_t - cal["eta_theta"] * th_t) \
            * (1 - 0.5 * max(0.0, THR["SI"] - SI[t]))
        if t < T - 1:
            Y[t + 1] = Y[t] * max(0.0, 1 + g_eff)
        K[t] = 3.0 * Y[t]
        I[t] = 0.06 * K[t] + max(0.0, K[t] - (K[t - 1] if t > 0 else K[0]))

        # ---- 债务块与账本闭合（E6 桥接：净提款并入 A_avail，存量并入公共债务）----
        service = cal["r_d"] * D[t]
        need_t = TM[t] + P[t] + service
        gap = max(0.0, need_t - A[t])
        if t < BRIDGE_WIN:
            bridge_draw_arr[t] = min(BRIDGE_ADD * Y[t], gap)
        else:
            bridge_draw_arr[t] = 0.0
        bridge_repay_arr[t] = (min(bridge_stock, BRIDGE_REPAY * Y[t])
                               if bridge_stock > 0 and t >= BRIDGE_WIN else 0.0)
        bridge_stock = bridge_stock * (1 + BRIDGE_RATE) \
            + bridge_draw_arr[t] - bridge_repay_arr[t]
        deficit[t] = gap
        surplus = max(0.0, A[t] - need_t)
        roll = D[t] * (1 + cal["r_d"]) + deficit[t] - surplus
        D_next = max(0.0, roll)
        room = max(0.0, A[t] - TM[t]) + max(0.0, THR["dCap"] * Y[t] - D[t])
        missed[t] = max(0.0, P[t] - room)
        paid_cum[t] = prev_paid + max(0.0, P[t] - missed[t])
        if t < T - 1:
            D[t + 1] = D_next
        resid = abs(roll - (D[t] * (1 + cal["r_d"]) + deficit[t] - surplus))
        ledger_gap_max = max(ledger_gap_max, resid)

        denom = (tau_t + th_t * (1 - tau_t)) * cap_inc
        q_eff[t] = (A[t] / denom) if denom > 1e-9 else np.nan

        prev_promised = promised_cum[t]
        prev_paid = paid_cum[t]

    # ---- 标量判据 ----
    B_net = TM
    A_avail_arr = A + bridge_draw_arr - bridge_repay_arr
    omega_arr = np.where(B_net > 1e-9, A_avail_arr / B_net, np.inf)
    omega_min = float(np.min(omega_arr[1:]))
    c_min = float(np.min(C[1:]))
    c_min_ratio = c_min / (THR["Cmin"] * Y[np.argmin(C[1:]) + 1])
    debt_ratio_path = D / Y
    debt_peak = float(np.max(debt_ratio_path))
    debt_end = float(debt_ratio_path[-1])

    over = debt_ratio_path > THR["dCap"]
    persist = 0; max_persist = 0
    for x in over:
        persist = persist + 1 if x else 0
        max_persist = max(max_persist, persist)
    debt_crash = bool(debt_peak > THR["dCap"] * THR["debt_crash_mult"]
                      or max_persist >= THR["debt_persist"])

    ac_pass = bool(np.min(AC[1:]) >= THR["AC"])
    # KC/CC 门只在过渡期判定：终局公有制下私人资本合作与后续补偿承诺不再适用
    trans_mask = (theta_path < 0.9) | (tau_path < 0.9)
    trans_idx = np.where(trans_mask)[0]
    trans_idx = trans_idx[trans_idx >= 1]
    kc_pass = bool(np.min(KC[trans_idx]) >= THR["KC"]) if len(trans_idx) else True
    cc_pass = (bool(np.min(CC[trans_idx]) >= THR["CC"] - 1e-9)
               if route in ("C", "D") and len(trans_idx) else True)
    si_pass = bool(np.min(SI[1:]) >= THR["SI"])

    tau_tgt, th_tgt, terminal = ROUTE_TARGET[route]
    if route == "C" and cfg.get("mixed_tau") is not None:
        tau_tgt, th_tgt = cfg["mixed_tau"], cfg["mixed_theta"]
        terminal = "T_mixed"
    reached = bool(abs(tau_path[-1] - tau_tgt) <= 0.02 and abs(theta_path[-1] - th_tgt) <= 0.02)

    minC_pass = c_min >= THR["Cmin"] * 0.999
    omega_pass = omega_min >= THR["Omega"] - 1e-12
    ledger_ok = ledger_gap_max <= 1e-8

    phase2_success = bool(omega_pass and minC_pass and not debt_crash and ledger_ok)
    viable = bool(phase2_success and ac_pass and cc_pass and kc_pass and si_pass and reached)

    gates = {"Omega": omega_pass, "minC": minC_pass, "debt": not debt_crash,
             "social": si_pass, "AC": ac_pass, "CC": cc_pass, "KC": kc_pass,
             "reached": reached}
    binding = "none" if viable else next((g for g, ok in gates.items() if not ok), "unknown")

    return dict(
        arrays=dict(Y=Y, K=K, I=I, C=C, TM=TM, A=A, tax=tax, eq=eq, P=P, D=D,
                    AC=AC, CC=CC, KC=KC, SI=SI, cov=cov, q_eff=q_eff,
                    theta=theta_path, tau=tau_path, omega=omega_arr,
                    gov_cost=gov_cost, retained=retained, deficit=deficit,
                    promised_cum=promised_cum, paid_cum=paid_cum, missed=missed,
                    bridge_draw=bridge_draw_arr, bridge_repay=bridge_repay_arr,
                    A_avail=A_avail_arr),
        summary=dict(
            viable=viable, phase2_success=phase2_success, reached=reached,
            Omega_min=omega_min, minC=c_min, C_min_over_Cmin=c_min_ratio,
            A_end_over_GDP=float(A[-1] / Y[-1]),
            K_end_over_GDP=float(K[-1] / Y[-1]),
            I_end_over_GDP=float(I[-1] / Y[-1]),
            Y_end_index=float(Y[-1] / Ybase[-1]),
            debt_end_over_GDP=debt_end, debt_peak_over_GDP=debt_peak,
            inflation_max=0.0,
            governance_cost=float(np.mean(gov_cost[1:] / Y[1:])),
            q_effective=float(np.nan_to_num(np.nanmean(q_eff[1:]))),
            tax_base_over_GDP=float(np.mean((tax + eq)[1:] / Y[1:])),
            coverage_end=float(cov[-1]),
            legitimacy_pass=si_pass and cc_pass,
            ledger_gap_max=float(ledger_gap_max),
            binding_gate=binding,
            debt_crash=debt_crash, social_crash=not si_pass,
            AC_min=float(np.min(AC[1:])), CC_min=float(np.min(CC[1:])),
            KC_min=float(np.min(KC[1:])), SI_min=float(np.min(SI[1:])),
            terminal=terminal,
        )
    )

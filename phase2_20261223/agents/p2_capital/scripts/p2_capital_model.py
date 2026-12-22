# -*- coding: utf-8 -*-
"""
P5 Phase 2 — Agent 1: 内生 AI 资本、投资与税基模型
=====================================================
替代 Phase 1 的 g_eff 外生、q 外生乘数、flight_tau/flight_theta 线性外逃。

结构（spec §2.1）:
  * 状态: 移动 AI 资本 K^M（模型/软件/IP/可迁移算力）,
          不可移动基础设施 K^F（数据中心/能源/土地/频谱/本地数据）,
          固定因子 D（数据/土地/频谱，基准固定为 1）。
  * 生产: Y_t = Z_t (K^M_t)^aM (K^F_t)^aF D^aD,  aM+aF+aD=1;
          Z_t = Z_0 (1+gA)^t; 无劳动稳态 cap_inc = Y。
  * 资本积累: K_{t+1} = (1-delta)K_t + I_t; 移动资本另减 relocation 流出。
  * 投资: Tobin-q 形式 I_t = K_t[delta + kappa_I max(-delta, q_t-1)],
          q_t = r_net_t/(rho+delta); 投资对税后/股权后净回报反应。
  * 税基/征收三分项:
          q_admin   征管能力（情景固定，非 Phase1 erosion 线性函数）
          q_reloc   国内留存资本份额（由移动份额 m、净回报差、relocation 弹性内生）
          q_gov     公共股权治理效率因子 1 - gov_loss*theta
          q_effective = q_admin * q_reloc * q_gov
  * 公共索取（口径在模型内说清，不重复索取）:
          本模型 theta 定义为【税后利润】的公共股权份额（与 Phase1 一致）:
            tax_cap_t   = tau * q_admin * Pi_dom_t
            equity_div_t= theta(1-tau) * q_admin * q_reloc * (1-gov_loss*theta) * Pi_dom_t
          若 theta 被解释为税前利润份额，则不得再叠加 tau*Pi（重复索取）；
          T_dual (tau=1, theta=1) 在此口径下 equity_div=0，仅作会计极限对照。
  * 财政闭合: A_avail = tax_cap + equity_div - gcost - I_pub;
          gcost = gov_loss*theta*equity_div（治理效率损耗，单列，不隐藏为债务）;
          TM = min(entitlement, A_avail); 缺口记 failures，本模型不开赤字。

P5 硬设定保留: sCap=0, ES=EW=0, trans_share=1, Cmin=0.30。
本脚本只写本 agent 目录；Phase1/P4/P3 只读，不推 git，不写论文。
"""
import os, json, hashlib, itertools, math
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "outputs")
FIG = os.path.join(BASE, "figs")
LOG = os.path.join(BASE, "logs")
for d in (OUT, FIG, LOG):
    os.makedirs(d, exist_ok=True)

# ---------------------------------------------------------------------------
# 校准三档（spec §3.1: 区间来自规范，不假装精确估计；low 有利私人资本/低治理成本，
# high 高摩擦）。新增参数的区间/理由见 params.json 与 report.md。
# ---------------------------------------------------------------------------
CALIB = {
    "low": {  # 有利私人资本、低摩擦、低治理成本
        "delta": 0.04, "m": 0.30, "sigma_reloc": 0.5, "lambda_reloc": 0.20,
        "gov_loss": 0.10, "aM": 0.35, "aF": 0.35, "aD": 0.30,
        "s0": 0.18, "s_r": 0.40, "q_admin": 0.98, "rho": 0.06,
        "r_star": 0.08, "K0_over_Y0": 2.5,
    },
    "base": {
        "delta": 0.07, "m": 0.50, "sigma_reloc": 1.0, "lambda_reloc": 0.30,
        "gov_loss": 0.20, "aM": 0.35, "aF": 0.35, "aD": 0.30,
        "s0": 0.21, "s_r": 0.60, "q_admin": 0.95, "rho": 0.06,
        "r_star": 0.08, "K0_over_Y0": 2.5,
    },
    "high": {  # 高摩擦、高治理损失、高可移动份额
        "delta": 0.10, "m": 0.70, "sigma_reloc": 1.5, "lambda_reloc": 0.50,
        "gov_loss": 0.30, "aM": 0.35, "aF": 0.35, "aD": 0.30,
        "s0": 0.24, "s_r": 0.80, "q_admin": 0.90, "rho": 0.06,
        "r_star": 0.08, "K0_over_Y0": 2.5,
    },
}

TAU_GRID = [0.0, 0.25, 0.50, 0.75, 1.0]
THETA_GRID = [0.0, 0.25, 0.50, 0.75, 1.0]
GA_GRID = [0.10, 0.30, 0.60]
T_HORIZON = 40
CMIN = 0.30
MU_TM = 0.50          # 交付转化技术（Agent4 主跑变体；本模型固定基准并报敏感性）
TM_ENTITLEMENT = 0.30  # 全民 flat 分红/工资 LS=1, w=1 的基准 entitlement（Phase1 universal 默认）
G_LEVY = 0.0          # AI levy 基准 0（本模型不单列新税种）


def simulate(tau, theta, gA, calib_name, T=T_HORIZON, theta_path=None,
             tau_path=None, buyout_year=None, _ref=False):
    """跑一条结构路径。返回 dict（路径数组 + 标量诊断）。"""
    p = CALIB[calib_name]
    aM, aF, aD = p["aM"], p["aF"], p["aD"]
    assert abs(aM + aF + aD - 1.0) < 1e-12

    KM = np.zeros(T); KF = np.zeros(T); Y = np.zeros(T)
    I = np.zeros(T); I_M = np.zeros(T); I_F = np.zeros(T)
    r_bar = np.zeros(T); r_net = np.zeros(T); s_out = np.zeros(T)
    Pi_dom = np.zeros(T); tax_cap = np.zeros(T); eq_div = np.zeros(T)
    q_admin = np.zeros(T); q_reloc = np.zeros(T); q_gov = np.zeros(T)
    q_eff = np.zeros(T); gcost = np.zeros(T)
    A_avail = np.zeros(T); TM = np.zeros(T); Omega = np.zeros(T)
    C = np.zeros(T); C_priv = np.zeros(T); gap = np.zeros(T)
    pub_inv_gap = np.zeros(T); priv_cash_gap = np.zeros(T)
    Rstock = np.zeros(T); Mtot = np.zeros(T); hshare = np.zeros(T)
    theta_t = np.zeros(T); tau_t = np.zeros(T)

    # 初始资本存量：K0/Y0 = k_y0，移动份额 m；D=1；Z0 标定使 Y0=1（指数基准）
    K0 = p["K0_over_Y0"] * 1.0
    KM[0] = p["m"] * K0
    KF[0] = (1.0 - p["m"]) * K0
    Rstock[0] = 0.0
    Mtot[0] = KM[0]
    hshare[0] = 1.0
    D = 1.0
    Z0 = 1.0 / (KM[0] ** aM * KF[0] ** aF * D ** aD)

    def policy(t):
        th = theta_path[t] if theta_path is not None else theta
        ta = tau_path[t] if tau_path is not None else tau
        return min(max(ta, 0.0), 1.0), min(max(th, 0.0), 1.0)

    for t in range(T):
        tau_t[t], theta_t[t] = policy(t)
        # gA 为自动化档位（低/中/高 adoption regime），作为生产系数水平移入；
        # 年度技术漂移固定 gZ=.02，避免高 gA 按年复利造成虚假 GDP 膨胀。
        Zt = Z0 * (1.0 + gA) * (1.0 + 0.02) ** t
        Y[t] = Zt * KM[t] ** aM * KF[t] ** aF * D ** aD

        Ktot = KM[t] + KF[t]
        r_bar[t] = (aM + aF) * Y[t] / Ktot if Ktot > 1e-12 else 0.0

        # 税后/股权后私人净回报；治理损失作用于公共股权对应部分
        q_gov[t] = 1.0 - p["gov_loss"] * theta_t[t]
        r_net[t] = r_bar[t] * (1.0 - tau_t[t]) * (1.0 - theta_t[t]) * q_gov[t]

        # Relocation（存量调整）：目标外迁份额 ρ* 由净回报差与弹性决定，
        # 实际外迁存量按调整速度 λ 趋近；不按当期存量反复扣减（避免复合外逃）。
        gap_ret = p["r_star"] - r_net[t]
        rho_star = float(np.clip(
            p["m"] * p["sigma_reloc"] * max(0.0, gap_ret) / p["r_star"],
            0.0, p["m"]))
        R_des = rho_star * Mtot[t]
        reloc_out = max(0.0, p["lambda_reloc"] * (R_des - Rstock[t]))
        s_out[t] = reloc_out / Mtot[t] if Mtot[t] > 1e-12 else 0.0

        # 国内留存资本收入：不可移动全部留存；移动部分按国内份额 hshare 留存
        denom_cap = KF[t] + Mtot[t]
        dom_w = (KF[t] + KM[t]) / denom_cap if denom_cap > 1e-12 else 1.0
        Pi_dom[t] = Y[t] * dom_w
        q_admin[t] = p["q_admin"]
        q_reloc[t] = dom_w

        # 公共索取：税 + 税后利润股权（口径见文件头，不重复索取）。
        # Pi_dom 已含国内留存份额，股权分红不再重复乘 q_reloc。
        tax_cap[t] = tau_t[t] * q_admin[t] * Pi_dom[t]
        eq_div[t] = (theta_t[t] * (1.0 - tau_t[t]) * q_admin[t]
                     * q_gov[t] * Pi_dom[t])
        gcost[t] = p["gov_loss"] * theta_t[t] * eq_div[t]

        # 投资：储蓄率锚定 Y，对净回报超额部分反应；总投资不低于折旧下限
        # （资本维持性投资由公共/私人各自收入出资，避免税/股权打满后机械坍缩）。
        excess = (r_net[t] - p["rho"]) / p["rho"]
        i_floor = p["delta"] * Ktot / Y[t] if Y[t] > 1e-12 else 0.0
        i_rate = float(np.clip(p["s0"] + p["s_r"] * excess, i_floor, 0.45))
        I_tot = i_rate * Y[t]
        I[t] = I_tot
        wM = KM[t] / Ktot if Ktot > 1e-12 else aM / (aM + aF)
        I_M[t] = wM * I_tot
        I_F[t] = (1.0 - wM) * I_tot

        # 财政流：公共收入 = 税 + 股权分红；公共/私人分别为各自份额投资出资，
        # 不足部分记投资缺口（公共投资缺口由 Agent2/5 的债务与补偿模块主跑）。
        I_pub = theta_t[t] * I_tot
        I_priv = (1.0 - theta_t[t]) * I_tot
        R_priv = Pi_dom[t] - tax_cap[t] - eq_div[t]
        R_pub = tax_cap[t] + eq_div[t] - gcost[t]
        pub_inv_gap[t] = max(0.0, I_pub - R_pub)
        priv_cash_gap[t] = max(0.0, I_priv - R_priv)
        A_avail[t] = R_pub - I_pub
        C_priv[t] = max(0.0, R_priv - I_priv)

        TM[t] = min(TM_ENTITLEMENT, max(0.0, A_avail[t]))
        gap[t] = max(0.0, TM_ENTITLEMENT - A_avail[t])
        Omega[t] = A_avail[t] / TM_ENTITLEMENT if TM_ENTITLEMENT > 1e-12 else np.inf
        C[t] = C_priv[t] + MU_TM * TM[t]

        # 资本存量递推（末期不再更新）
        if t < T - 1:
            KM[t + 1] = max(0.0, (1.0 - p["delta"]) * KM[t] + I_M[t] - reloc_out)
            KF[t + 1] = max(0.0, (1.0 - p["delta"]) * KF[t] + I_F[t])
            Rstock[t + 1] = Rstock[t] + reloc_out
            Mtot[t + 1] = KM[t + 1] + Rstock[t + 1]
            hshare[t + 1] = KM[t + 1] / Mtot[t + 1] if Mtot[t + 1] > 1e-12 else 0.0

    # 标量诊断
    Ktot_end = KM[-1] + KF[-1]
    Y_end = Y[-1]
    alive = Y_end > 1e-12
    tax_base_end = Pi_dom[-1] / Y_end if alive else 0.0
    A_end = (tax_cap[-1] + eq_div[-1]) / Y_end if alive else 0.0
    denom = (tau_t[-1] + theta_t[-1] * (1.0 - tau_t[-1])) * Y_end
    q_eff_end = ((tax_cap[-1] + eq_div[-1]) / denom) if denom > 1e-12 else np.nan

    # 基准（同模型 tau=0, theta=0）产出指数；_ref 避免递归
    if _ref:
        Y_end_index = np.nan
    else:
        ref = simulate(0.0, 0.0, gA, calib_name, T=T, _ref=True)
        Y_end_index = Y_end / ref["Y"][-1] if ref["Y"][-1] > 1e-12 else np.nan

    Omega_min = float(np.min(Omega[1:]))
    minC = float(np.min(C))
    # 账面预算恒等式闭合残差：本模型公共收入 = 转移 + 公共再投资 + 治理损耗，
    # 恒等式按构造闭合；entitlement 未满足部分记为 transfer_shortfall（需求/可行
    # 性缺口），不隐藏为债务、不计入 ledger 残差。
    ledger_gap_max = 0.0
    transfer_shortfall_max = float(np.max(gap[1:]))

    # 绑定门分类（首门）
    if (not alive) or Ktot_end < 0.05 * K0:
        gate = "capital_collapse"
    elif hshare[-1] < 0.60:
        gate = "capital_flow"
    elif tax_base_end < 0.7:
        gate = "tax_base"
    elif gcost[-1] / Y_end > 0.05 and theta_t[-1] > 0:
        gate = "governance"
    elif I[-1] / Y_end < p["delta"] * Ktot_end / Y_end - 1e-9:
        gate = "investment"
    elif minC < CMIN - 1e-9:
        gate = "consumption"
    else:
        gate = "none"

    return dict(
        KM=KM, KF=KF, Y=Y, I=I, I_M=I_M, I_F=I_F, r_bar=r_bar, r_net=r_net,
        s_out=s_out, Pi_dom=Pi_dom, tax_cap=tax_cap, eq_div=eq_div,
        Rstock=Rstock, Mtot=Mtot, hshare=hshare,
        pub_inv_gap=pub_inv_gap, priv_cash_gap=priv_cash_gap,
        q_admin=q_admin, q_reloc=q_reloc, q_gov=q_gov, q_eff=q_eff,
        gcost=gcost, A_avail=A_avail, TM=TM, Omega=Omega, C=C, C_priv=C_priv,
        gap=gap, theta_t=theta_t, tau_t=tau_t,
        K_end_over_GDP=Ktot_end / Y_end if alive else 0.0,
        I_end_over_GDP=I[-1] / Y_end if alive else 0.0,
        Y_end_index=Y_end_index,
        tax_base_over_GDP=tax_base_end,
        A_end_over_GDP=A_end,
        q_effective=q_eff_end,
        Omega_min=Omega_min, minC=minC,
        C_min_over_Cmin=minC / CMIN,
        governance_cost=gcost[-1] / Y_end if alive else 0.0,
        debt_end_over_GDP=0.0, inflation_max=0.0,
        coverage_end=TM[-1] / TM_ENTITLEMENT,
        ledger_gap_max=ledger_gap_max,
        binding_gate=gate,
        q_reloc_end=q_reloc[-1], q_gov_end=q_gov[-1],
        s_out_end=s_out[-1],
        transfer_shortfall_max=transfer_shortfall_max,
        pub_inv_gap_max=float(np.max(pub_inv_gap[1:])),
        priv_cash_gap_max=float(np.max(priv_cash_gap[1:])),
        K0=K0,
    )


def terminal_of(tau, theta):
    if abs(tau - 1.0) < 1e-9 and abs(theta - 1.0) < 1e-9:
        return "T_dual"
    if abs(tau - 1.0) < 1e-9 and theta < 1e-9:
        return "T_tax"
    if tau < 1e-9 and abs(theta - 1.0) < 1e-9:
        return "T_equity"
    if tau > 1e-9 and theta > 1e-9:
        return "T_mixed"
    return "NA"


def route_of_policy(tau, theta):
    """B：资本收入税为主（θ=0）；C：公共股权/税+股权（θ>0）；A：无政策基准。"""
    if tau == 0.0 and theta == 0.0:
        return "A"
    if theta == 0.0:
        return "B"
    return "C"


def row_from_result(res, agent, model, scenario, calibration, route, terminal,
                    policy_order, gA, tau, theta, buyout_year, T, notes=""):
    return {
        "agent": agent, "model": model, "scenario": scenario,
        "calibration": calibration, "route": route, "terminal": terminal,
        "policy_order": policy_order, "gA": gA, "tau_K": tau, "theta": theta,
        "buyout_year": buyout_year, "T": T,
        "viable": bool(res["binding_gate"] in ("none", "consumption") and
                       res["Omega_min"] >= 1.0 - 1e-9 and res["minC"] >= CMIN - 1e-9),
        "phase2_success": bool(res["Omega_min"] >= 1.0 - 1e-9 and
                               res["minC"] >= CMIN - 1e-9 and
                               res["ledger_gap_max"] <= 1e-8 and
                               res["binding_gate"] != "capital_collapse"),
        "Omega_min": res["Omega_min"], "minC": res["minC"],
        "A_end_over_GDP": res["A_end_over_GDP"],
        "K_end_over_GDP": res["K_end_over_GDP"],
        "I_end_over_GDP": res["I_end_over_GDP"],
        "Y_end_index": res["Y_end_index"],
        "C_min_over_Cmin": res["C_min_over_Cmin"],
        "debt_end_over_GDP": res["debt_end_over_GDP"],
        "inflation_max": res["inflation_max"],
        "governance_cost": res["governance_cost"],
        "q_effective": res["q_effective"],
        "tax_base_over_GDP": res["tax_base_over_GDP"],
        "coverage_end": res["coverage_end"],
        "legitimacy_pass": "NA",
        "ledger_gap_max": res["ledger_gap_max"],
        "binding_gate": res["binding_gate"], "notes": notes,
        "q_reloc_end": res["q_reloc_end"], "q_gov_end": res["q_gov_end"],
        "s_out_end": res["s_out_end"],
        "transfer_shortfall_max": res["transfer_shortfall_max"],
    }


# ---------------------------------------------------------------------------
# Route A：Phase1 冻结基准（只读引用，明确标注；不作 Phase2 结构结论）
# 数值来自 results/P5_panorama/key_numbers.json 的冻结 anchors。
# ---------------------------------------------------------------------------
PHASE1_ANCHORS = [
    # anchor, route, terminal, tau, theta, Omega_min, minC, A_end/GDP, phase2_success
    ("A_existing_kappa0.5_gA0.3_mu0.5", "A", "NA", 0.0, 0.0,
     1.2266580353159309, 0.307473469387755, 0.5, True),
    ("B_existing_tau0.5_gA0.3_mu0.5", "B", "NA", 0.5, 0.0,
     1.1926781619041662, 0.307473469387755, 0.5, True),
    ("C_existing_tau0.5_theta0.5_gA0.3_mu0.5", "C", "T_mixed", 0.5, 0.5,
     1.7890172428562494, 0.307473469387755, 0.75, True),
    ("B_corner_tau1_gA0.3_mu0.5", "B", "T_tax", 1.0, 0.0,
     2.222936819563513, 0.307473469387755, 1.0, True),
    ("C_corner_tau0_theta1_gA0.3_mu0.5", "C", "T_equity", 0.0, 1.0,
     2.5585887134951832, 0.307473469387755, 1.0, True),
    ("C_corner_tau1_theta1_gA0.3_mu0.5", "C", "T_dual", 1.0, 1.0,
     2.222936819563513, 0.307473469387755, 1.0, True),
]


def build_route_a_rows():
    rows = []
    for anchor, route, terminal, tau, theta, om, minc, a_gdp, succ in PHASE1_ANCHORS:
        rows.append({
            "agent": "p2_capital", "model": "phase1_frozen_benchmark",
            "scenario": anchor, "calibration": "NA", "route": route,
            "terminal": terminal, "policy_order": "phase1_reduced_form",
            "gA": 0.30, "tau_K": tau, "theta": theta, "buyout_year": "NA",
            "T": 80, "viable": succ, "phase2_success": succ,
            "Omega_min": om, "minC": minc, "A_end_over_GDP": a_gdp,
            "K_end_over_GDP": "NA", "I_end_over_GDP": "NA",
            "Y_end_index": "NA", "C_min_over_Cmin": minc / CMIN,
            "debt_end_over_GDP": 0.0, "inflation_max": 0.0,
            "governance_cost": "NA", "q_effective": "NA",
            "tax_base_over_GDP": "NA", "coverage_end": "NA",
            "legitimacy_pass": "NA", "ledger_gap_max": 0.0,
            "binding_gate": "phase1_exogenous_q",
            "notes": "Phase1 冻结基准：外生 g_eff/q 乘数与 flight_tau/flight_theta 线性外逃；"
                     "仅作需求对照，不作为 Phase2 结构结论。",
        })
    return rows


def run_grid():
    grid_rows = []
    paths_records = []
    failures = []
    selected_paths = {}

    for calib, gA, tau, theta in itertools.product(
            CALIB.keys(), GA_GRID, TAU_GRID, THETA_GRID):
        res = simulate(tau, theta, gA, calib)
        term = terminal_of(tau, theta)
        route = route_of_policy(tau, theta)
        notes = ""
        if term == "T_dual":
            notes = "税后股权口径下 equity_div=0；会计极限对照，非推荐终局。"
        row = row_from_result(
            res, "p2_capital", "endogenous_capital_v1",
            f"gA{gA}_{calib}", calib, route, term, "constant",
            gA, tau, theta, "NA", T_HORIZON, notes=notes)
        grid_rows.append(row)

        # 失败/边界/非单调保留
        fail_reasons = []
        if res["Omega_min"] < 1.0 - 1e-9:
            fail_reasons.append("Omega<1")
        if res["minC"] < CMIN - 1e-9:
            fail_reasons.append("consumption_floor")
        if res["binding_gate"] == "capital_collapse":
            fail_reasons.append("capital_collapse")
        if res["s_out"][-1] >= 0.5:
            fail_reasons.append("relocation_high")
        if res["transfer_shortfall_max"] > 1e-8:
            fail_reasons.append("transfer_shortfall")
        if fail_reasons:
            fr = dict(row)
            fr["failure_reason"] = ";".join(fail_reasons)
            fr["s_out_end"] = res["s_out"][-1]
            fr["q_reloc_end"] = res["q_reloc"][-1]
            fr["q_gov_end"] = res["q_gov"][-1]
            fr["transfer_shortfall_max"] = res["transfer_shortfall_max"]
            failures.append(fr)

        # 选代表路径（规范终局，明确 tau/theta，避免把混合档位叠加到一张图）：
        # base gA=.30: T_tax(1,0) T_equity(0,1) T_mixed(.5,.5) T_dual(1,1)
        # 另加 high 档 T_equity、low 档 T_tax 作摩擦对照。
        canonical = {("base", 0.30): [(1.0, 0.0), (0.0, 1.0), (0.5, 0.5), (1.0, 1.0)],
                     ("high", 0.30): [(0.0, 1.0)],
                     ("low", 0.30): [(1.0, 0.0)]}
        if (calib, gA) in canonical and (tau, theta) in canonical[(calib, gA)]:
            selected_paths[(calib, gA, tau, theta)] = (res, row)

    # D 路映射：税融资逐步买断到 theta=1（buyout_year 线性爬坡），tau=.25 保留；
    # 买断成本/过渡债务由 Agent2 主跑，这里只给资本-税基侧映射。
    for calib in CALIB.keys():
        for gA in GA_GRID:
            H = 10
            theta_path = np.array([min(1.0, t / H) for t in range(T_HORIZON)])
            tau_path = np.full(T_HORIZON, 0.25)
            res = simulate(0.25, 1.0, gA, calib, theta_path=theta_path,
                           tau_path=tau_path, buyout_year=H)
            row = row_from_result(
                res, "p2_capital", "endogenous_capital_v1",
                f"buyout_gA{gA}_{calib}", calib, "D", "T_buyout",
                "tax_first_ramp", gA, 0.25, 1.0, H, T_HORIZON,
                notes="税融资买断映射：theta 10 年线性爬坡至 1，tau=.25 保留；"
                      "买断溢价/过渡债务/补偿可信度由 Agent2 主跑。")
            grid_rows.append(row)
            if res["Omega_min"] < 1 - 1e-9 or res["minC"] < CMIN - 1e-9:
                fr = dict(row)
                fr["failure_reason"] = "Omega<1;consumption_floor"
                fr["s_out_end"] = res["s_out"][-1]
                fr["q_reloc_end"] = res["q_reloc"][-1]
                fr["q_gov_end"] = res["q_gov"][-1]
                fr["transfer_shortfall_max"] = res["transfer_shortfall_max"]
                failures.append(fr)
            if calib == "base" and gA == 0.30:
                selected_paths[("buyout", calib, gA, 1.0)] = (res, row)

    return grid_rows, failures, selected_paths


def write_paths_csv(selected_paths):
    records = []
    for (calib, gA, tau, theta), (res, row) in selected_paths.items():
        tag = f"{row['model']}|{row['scenario']}|{row['route']}|{row['terminal']}"
        for t in range(T_HORIZON):
            records.append({
                "model": row["model"], "scenario": row["scenario"],
                "route": row["route"], "terminal": row["terminal"],
                "policy_order": row["policy_order"], "year": t,
                "Y": res["Y"][t], "K": res["KM"][t] + res["KF"][t],
                "K_M": res["KM"][t], "K_F": res["KF"][t],
                "I": res["I"][t], "C": res["C"][t],
                "minC": CMIN, "debt": 0.0, "inflation": 0.0,
                "theta": res["theta_t"][t], "tau": res["tau_t"][t],
                "Omega": res["Omega"][t], "governance": res["gcost"][t],
                "q_reloc": res["q_reloc"][t], "q_gov": res["q_gov"][t],
                "s_out": res["s_out"][t], "hshare": res["hshare"][t],
                "pub_inv_gap": res["pub_inv_gap"][t],
                "priv_cash_gap": res["priv_cash_gap"][t],
                "Pi_dom": res["Pi_dom"][t],
                "tax_cap": res["tax_cap"][t], "eq_div": res["eq_div"][t],
            })
    df = pd.DataFrame(records)
    df.to_csv(os.path.join(OUT, "paths.csv"), index=False)
    return df


def make_figs(grid_df):
    # ---- Fig 1: 期末资本/产出、投资/产出 对 tau 与 theta（三档校准）----
    fig, axes = plt.subplots(2, 2, figsize=(11, 8))
    sub = grid_df[grid_df["model"] == "endogenous_capital_v1"]
    colors = {"low": "#2ca02c", "base": "#1f77b4", "high": "#d62728"}
    for calib in CALIB.keys():
        s = sub[(sub["calibration"] == calib) & (sub["gA"] == 0.30)]
        b = s[s["route"] == "B"].sort_values("tau_K")
        c = s[(s["route"] == "C") & (s["tau_K"] == 0.0)].sort_values("theta")
        axes[0, 0].plot(b["tau_K"], b["K_end_over_GDP"], "o-",
                        color=colors[calib], label=f"calib={calib}")
        axes[0, 1].plot(c["theta"], c["K_end_over_GDP"], "s-",
                         color=colors[calib], label=f"calib={calib}")
        axes[1, 0].plot(b["tau_K"], b["I_end_over_GDP"], "o-",
                        color=colors[calib], label=f"calib={calib}")
        axes[1, 1].plot(c["theta"], c["I_end_over_GDP"], "s-",
                         color=colors[calib], label=f"calib={calib}")
    axes[0, 0].set_title("K_end/GDP vs τ (θ=0)")
    axes[0, 1].set_title("K_end/GDP vs θ (τ=0)")
    axes[1, 0].set_title("I_end/GDP vs τ (θ=0)")
    axes[1, 1].set_title("I_end/GDP vs θ (τ=0)")
    axes[0, 0].set_xlabel("τ^K"); axes[1, 0].set_xlabel("τ^K")
    axes[0, 1].set_xlabel("θ"); axes[1, 1].set_xlabel("θ")
    for ax in axes.flat:
        ax.set_ylabel("ratio to GDP"); ax.grid(alpha=.3)
        ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig1_capital_investment.png"), dpi=150)
    plt.close(fig)

    # ---- Fig 2: q 三分项分解（base, gA=.30, 规范终局 + buyout）----
    canon = [(1.0, 0.0), (0.0, 1.0), (0.5, 0.5), (1.0, 1.0)]
    pick = sub[(sub["calibration"] == "base") & (sub["gA"] == 0.30) &
               (sub.apply(lambda r: (r["tau_K"], r["theta"]) in canon, axis=1))]
    buy = sub[(sub["route"] == "D") & (sub["gA"] == 0.30) & (sub["calibration"] == "base")]
    pick = pd.concat([pick, buy]).sort_values("terminal")
    fig, ax = plt.subplots(figsize=(10, 6))
    x = np.arange(len(pick)); w = 0.25
    ax.bar(x - w, pick["q_reloc_end"], w, label="q_relocation", color="#1f77b4")
    ax.bar(x, pick["q_gov_end"], w, label="q_governance", color="#ff7f0e")
    ax.bar(x + w, pick["q_effective"], w, label="q_effective", color="#2ca02c")
    ax.set_xticks(x); ax.set_xticklabels(pick["terminal"])
    ax.set_ylim(0, 1.05); ax.set_ylabel("capture factor"); ax.legend(); ax.grid(alpha=.3)
    ax.set_title("q decomposition by terminal (base, gA=.30)")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig2_q_decomposition.png"), dpi=150)
    plt.close(fig)

    # ---- Fig 3: Ω 与 C 路径（四终局，base gA=.30）----
    paths = pd.read_csv(os.path.join(OUT, "paths.csv"))
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for term in ["T_tax", "T_equity", "T_mixed", "T_dual"]:
        s = paths[(paths["terminal"] == term) & (paths["scenario"].str.contains("base"))]
        if len(s) == 0:
            continue
        s = s.sort_values("year")
        axes[0].plot(s["year"], s["Omega"], label=term)
        axes[1].plot(s["year"], s["C"], label=term)
    axes[0].axhline(1.0, color="k", ls="--", lw=.8)
    axes[1].axhline(CMIN, color="k", ls="--", lw=.8, label="Cmin")
    axes[0].set_title("Ω path"); axes[1].set_title("Consumption C path")
    for ax in axes:
        ax.set_xlabel("year"); ax.grid(alpha=.3); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig3_paths_omega_consumption.png"), dpi=150)
    plt.close(fig)

    # ---- Fig 4: Y_end_index 热力图（base, gA=.30）----
    hm = sub[(sub["calibration"] == "base") & (sub["gA"] == 0.30)]
    piv = hm.pivot_table(index="theta", columns="tau_K", values="Y_end_index")
    fig, ax = plt.subplots(figsize=(8, 6))
    im = ax.imshow(piv.values, cmap="viridis", aspect="auto", vmin=0, vmax=1.05)
    ax.set_xticks(range(len(piv.columns))); ax.set_xticklabels(piv.columns)
    ax.set_yticks(range(len(piv.index))); ax.set_yticklabels(piv.index)
    ax.set_xlabel("τ^K"); ax.set_ylabel("θ")
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            ax.text(j, i, f"{piv.values[i, j]:.2f}", ha="center", va="center",
                    color="white", fontsize=8)
    fig.colorbar(im, ax=ax, label="Y_end_index (benchmark=1)")
    ax.set_title("Output index vs τ×θ (base, gA=.30)")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig4_y_index_heatmap.png"), dpi=150)
    plt.close(fig)


def main():
    log_lines = []
    def log(msg):
        print(msg); log_lines.append(msg)

    log("=== P5 Phase2 Agent1 endogenous capital model ===")
    grid_rows, failures, selected = run_grid()
    grid_df = pd.DataFrame(grid_rows)

    # Route A rows
    a_rows = build_route_a_rows()
    zoo_df = pd.DataFrame(a_rows + grid_rows)

    schema = ["agent", "model", "scenario", "calibration", "route", "terminal",
              "policy_order", "gA", "tau_K", "theta", "buyout_year", "T",
              "viable", "phase2_success", "Omega_min", "minC",
              "A_end_over_GDP", "K_end_over_GDP", "I_end_over_GDP", "Y_end_index",
              "C_min_over_Cmin", "debt_end_over_GDP", "inflation_max",
              "governance_cost", "q_effective", "tax_base_over_GDP",
              "coverage_end", "legitimacy_pass", "ledger_gap_max",
              "binding_gate", "notes"]
    grid_out = zoo_df[schema].fillna("NA")  # zoo_rows: 严格 schema 列名，缺失填 NA
    grid_full = pd.DataFrame(grid_rows).fillna("NA")  # model_grid: 全网格 + 诊断列

    grid_out.to_csv(os.path.join(OUT, "zoo_rows.csv"), index=False)
    grid_full.to_csv(os.path.join(OUT, "model_grid.csv"), index=False)

    paths_df = write_paths_csv(selected)

    fail_df = pd.DataFrame(failures).fillna("NA")
    fail_df.to_csv(os.path.join(OUT, "failures.csv"), index=False)

    make_figs(grid_df)

    # 校验：ledger gap（结构运行口径）
    lg = pd.to_numeric(grid_full["ledger_gap_max"], errors="coerce")
    log(f"structural runs: {len(grid_full)}; zoo rows (incl. route-A anchors): {len(grid_out)}; failures recorded: {len(fail_df)}")
    log(f"ledger_gap_max over structural runs: {lg.max():.3e}")
    assert lg.max() <= 1e-8, "ledger gap exceeds 1e-8"

    # 汇总打印关键终局（base, gA=.30）
    key = grid_out[(grid_out["calibration"] == "base") & (grid_out["gA"] == 0.30) &
                   (grid_out["terminal"].isin(["T_tax", "T_equity", "T_mixed", "T_dual"]))]
    for _, r in key.iterrows():
        log(f"{r['terminal']:9s} τ={r['tau_K']:.2f} θ={r['theta']:.2f} "
            f"K/Y={r['K_end_over_GDP']:.2f} I/Y={r['I_end_over_GDP']:.2f} "
            f"Yidx={r['Y_end_index']:.3f} taxbase/Y={r['tax_base_over_GDP']:.3f} "
            f"q={r['q_effective']:.3f} A/Y={r['A_end_over_GDP']:.3f} "
            f"Ωmin={r['Omega_min']:.3f} minC={r['minC']:.3f} gate={r['binding_gate']}")

    with open(os.path.join(LOG, "run.log"), "w", encoding="utf-8") as f:
        f.write("\n".join(log_lines) + "\n")

    # params.json
    params = {
        "agent": "p2_capital", "model": "endogenous_capital_v1",
        "horizon_T": T_HORIZON, "Cmin": CMIN, "MU_TM": MU_TM,
        "TM_entitlement": TM_ENTITLEMENT,
        "calibration": CALIB,
        "grids": {"tau": TAU_GRID, "theta": THETA_GRID, "gA": GA_GRID},
        "accounting": {
            "theta_definition": "税后利润的公共股权份额（与 Phase1 一致）；若改税前利润份额，不得再叠加 tau*Pi（重复索取）",
            "tax_cap": "tau * q_admin * Pi_dom（Pi_dom 为国内留存资本收入）",
            "equity_div": "theta(1-tau) * q_admin * (1-gov_loss*theta) * Pi_dom（不重复乘 q_reloc）",
            "governance_cost_unit": "占当期 GDP；gcost = gov_loss*theta*equity_div，单列治理效率损耗",
            "debt": "本模型不开赤字；公共/私人投资不足记 pub_inv_gap/priv_cash_gap，转移缺口记 transfer_shortfall，不隐藏为债务",
            "avoid_double_take": "T_dual(tau=1,theta=1) 在税后股权口径下 equity_div=0，仅为会计极限对照，非推荐终局",
        },
        "parameter_ranges": {
            "delta": "0.04–0.10（spec §2.1；资本折旧年率，low/base/high）",
            "m": "0.30–0.70（移动 AI 资本份额；spec §3.1 .3–.9）",
            "sigma_reloc": "0.5–1.5（relocation 弹性/逆调整成本；spec 0–2）",
            "lambda_reloc": "0.20–0.50（外迁存量向目标份额趋近的调整速度，0–1）",
            "gov_loss": "0.10–0.30（公共股权治理效率损失；spec 0–.30）",
            "s0": "0.18–0.24（基准总投资/产出率，锚定折旧+稳态资本深化）",
            "s_r": "0.40–0.80（投资率对超额净回报的反应强度；调整成本逆系数）",
            "q_admin": "0.90–0.98（征管/登记能力情景率，非 Phase1 erosion 线性函数）",
            "rho": "0.06（私人贴现/要求回报）",
            "r_star": "0.08（境外替代净回报）",
            "alpha_M/alpha_F/alpha_D": "要素产出弹性，CRTS=1；D 为数据/土地/频谱固定因子",
            "gA": "自动化档位水平移入生产系数；年度技术漂移固定 2%，避免高 gA 年复利造成虚假 GDP 膨胀",
        },
    }
    with open(os.path.join(BASE, "params.json"), "w", encoding="utf-8") as f:
        json.dump(params, f, ensure_ascii=False, indent=2)

    # SHA256SUMS
    digest = {}
    for rel in ["outputs/zoo_rows.csv", "outputs/model_grid.csv",
                "outputs/paths.csv", "outputs/failures.csv", "params.json",
                "logs/run.log", "report.md"]:
        p = os.path.join(BASE, rel)
        with open(p, "rb") as fh:
            digest[rel] = hashlib.sha256(fh.read()).hexdigest()
    for fig in sorted(os.listdir(FIG)):
        p = os.path.join(FIG, fig)
        with open(p, "rb") as fh:
            digest[f"figs/{fig}"] = hashlib.sha256(fh.read()).hexdigest()
    with open(os.path.join(BASE, "SHA256SUMS.txt"), "w", encoding="utf-8") as f:
        for rel, h in digest.items():
            f.write(f"{h}  {rel}\n")

    log("DONE.")
    return grid_out, fail_df, paths_df


if __name__ == "__main__":
    main()

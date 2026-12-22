# -*- coding: utf-8 -*-
"""
P5 Phase 2 / Agent 4 — 交付（社会分红）结构模型
=================================================
硬设定：sCap=0, ES=0, EW=0, trans_share=1（彻底去工作化）。

本模块替代 Phase 1 的 reduced-form 交付假设：
  * μ_TM 固定            -> μ_design 按设计显式给定，且账单/转化/覆盖三条链分开；
  * φ 单一规则           -> existing / universal / NIT / public_goods / combo 五类设计；
  * 漏损只降消费         -> admin（行政成本）与 leak（漏损/冒领）分别入账单链；
  * 无覆盖率/申领率/时滞 -> omit（排除误差/申领率）、bridge/phase-in（时滞与桥接）显式建模。

融资侧接入 Phase 1 冻结引擎（只读调用）：
  * A 路：κ 外生可征用（诊断基准，approp_rate 按财政能力档）；
  * B 路：tax，A_t = τ^K·q·cap_inc（θ=0）；
  * C 路：equity，A_t = τ^K·q·cap_inc + θ(1−τ^K)·q·cap_inc·(1−gov_loss·θ)。
  主网格摩擦档取 ideal 上界（flight/erosion/gov_loss=0）；财政能力档通过征管标量
  q_cap 与行政成本作用，不沿用 Phase 1 的线性 flight 乘数。

会计口径（Plan A 净成本，与 Phase 1 一致）：
  E_t       = 法定权益账单（现金/实物 bundle，未压缩）
  admin_t   = α_admin·paid_t（行政/交付成本，按实付账单计提）
  Need_t    = E_t·(1+α_admin)（法定权益总需求，Ω 分母）
  paid_t    = min(E_t, max(0, R_t/(1+α)))：财政不足时按资源压缩发放（同引擎压缩逻辑）
  burden_t  = paid_t + admin_t
  A_avail_t = q_cap·A_engine_t + land_t + 桥接净提款
  Ω_t       = A_avail_t / Need_t
  消费      C_t = 工资消费 + μ_design·(1−leak)·paid_t/LS
  缺口      deficit_t = max(0, burden_t − A_avail_t)；缺口先由债务空间(dCap)补足，
             超出部分记 ledger_gap（模型内未融资残差，要求 ≤1e-8；非零即崩溃行，保留）。
"""
import os
import sys
import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import china_macro_model_p5 as p5  # Phase 1 冻结引擎（只读调用）

# ---------------------------------------------------------------------------
# 固定标定（来自 Phase 1 引擎 v4/Params 默认值，不作估计）
# ---------------------------------------------------------------------------
LS = 1.0
W = 1.0
C_Q = 0.30                      # Cmin = q·w·LS，q=0.30
CMIN = C_Q * W * LS
D_CAP = 0.73                    # 显性债务/GDP 上限（Phase 1 dCap）
B_GOV0 = 0.685                  # 初始显性债务/GDP（Phase 1 B_gov0）
ALPHA_S = 0.60                  # 社会压力系数（Phase 1）
STRESS_THRESH = 0.50
SOC_PERIOD = 10
LAND0 = 0.036
LAND_DECAY = 0.03

# 财政能力档：征管标量 q_cap（税/租评估、征收率）；A 路同时给 approp_rate
FISCAL_CAP = {
    'low':  dict(q_cap=0.70, approp=0.25),
    'mid':  dict(q_cap=0.85, approp=0.50),
    'high': dict(q_cap=1.00, approp=0.75),
}

# 各设计行政成本占实付账单比例（α_admin）： targeted 现金需资格审核；全民现金行政最轻；
# NIT 需收入核验；实物配给需物流/维护；组合居中。情景参数，非估计。
ADMIN_COST = {
    'existing':       0.08,
    'universal':      0.03,
    'nit':            0.10,
    'public_goods':   0.12,
    'combo':          0.08,
}

DESIGNS = ['existing', 'universal', 'nit', 'public_goods', 'combo']


def _engine_macro(route, gA, fiscal, tau_K=0.5, theta=0.0, terminal='NA'):
    """调用冻结引擎取宏观/财政路径；同一 (route,gA,fiscal,terminal) 缓存复用。"""
    cap = FISCAL_CAP[fiscal]
    kw = dict(chi_endog=False, gA=gA, sCap=0.0, trans_share=1.0,
              ration_finance=True, transfer_design='existing', mu_TM=0.5,
              transfer_leakage=0.0, coverage_omit=0.0)
    if route == 'A':
        kw.update(financing_mode='kappa', approp_rate=cap['approp'])
    elif route == 'B':
        kw.update(financing_mode='tax', tau_K=tau_K, theta=0.0)
    elif route == 'C':
        kw.update(financing_mode='equity', tau_K=tau_K, theta=theta)
    par = p5.ChinaParams(**kw)
    r = p5.simulate_china(par)
    return r


def _entitlement(design, t, u, LD, Urem, w_real, mu, phi, leak, omit,
                 univ_rate, taper, bridge_on, pay_lag=0, phase_in_years=10):
    """返回 (E_t 法定账单, reached_full_t 未压缩覆盖人数)。

    pay_lag: 登记/支付时滞（年）；ramp_t = clamp((t−pay_lag+1)/2, 0, 1)，
    时滞内覆盖与发放按 ramp 折减（账单权益计提，现金/实物滞后到位）。
    """
    elig = 1.0 - omit
    ramp = max(0.0, min(1.0, (t - pay_lag + 1) / 2.0))
    if design == 'existing':
        phi_t = min(phi, 0.15 + 0.50 * u)
        n_recip = Urem * elig * ramp
        E = n_recip * phi_t * W
        reached = n_recip
    elif design == 'universal':
        phase_in = min(1.0, t / phase_in_years) if bridge_on else 1.0
        rate_t = univ_rate * phase_in * ramp
        E = LS * elig * rate_t * W
        reached = LS * elig * ramp
    elif design == 'nit':
        G = phi * W
        b_emp = max(0.0, G - taper * w_real)
        b_un = G
        n_emp = LD * ramp
        n_un = Urem * ramp
        E = n_emp * b_emp + n_un * b_un
        reached = n_un + n_emp * (1.0 if b_emp > 0 else 0.0)
        reached *= elig
    elif design == 'public_goods':
        bundle = phi * W
        E = LS * elig * bundle * ramp
        reached = LS * elig * ramp
    elif design == 'combo':
        phase_in = min(1.0, t / phase_in_years) if bridge_on else 1.0
        cash_rate = univ_rate * phase_in
        bundle = 0.30 * W
        E = LS * elig * (cash_rate + bundle) * ramp
        reached = LS * elig * ramp
    else:
        raise ValueError(design)
    return E, reached


# 设计默认支付/登记时滞（年）：现金直达最快；NIT 收入核验、实物配给物流维护最慢
PAY_LAG = {'existing': 1, 'universal': 1, 'nit': 2,
           'public_goods': 2, 'combo': 1}


def run_scenario(macro, design, mu, phi, leak, omit, gA, fiscal,
                 univ_rate=0.5, taper=0.4, bridge_on=False, pay_lag=None,
                 bridge_add=0.05, bridge_window=10, bridge_repay=0.05,
                 bridge_rate=0.04):
    """在缓存宏观路径上跑一次交付设计叠加。返回路径数组与标量摘要。"""
    T = len(macro['GDP'])
    GDP = macro['GDP']; LD = macro['LD']; w_real = macro['w_real']
    Urem = macro['Urem']; A_eng = macro['A_t_arr']; land = macro['land']
    i_arr = np.maximum(0.0, 0.02 + macro['pi'])   # 引擎口径 i=max(0,rn+pi)
    cap_inc = macro['cap_inc']
    cap = FISCAL_CAP[fiscal]
    q_cap = cap['q_cap']
    alpha_admin = ADMIN_COST[design]
    if pay_lag is None:
        pay_lag = PAY_LAG[design]

    E_arr = np.zeros(T); paid = np.zeros(T); admin = np.zeros(T)
    burden = np.zeros(T); Avail = np.zeros(T); Omega = np.zeros(T)
    C = np.zeros(T); reached = np.zeros(T); debt = np.zeros(T)
    bridge = np.zeros(T); stress = np.zeros(T); unfin = np.zeros(T)
    trans_c_arr = np.zeros(T); need = np.zeros(T)

    bridge_stock = 0.0; bridge_peak = 0.0
    B_gov = B_GOV0 * GDP[0]

    for t in range(T):
        u = float(Urem[t] / LS)
        E_t, reached_full = _entitlement(
            design, t, u, LD[t], Urem[t], w_real[t], mu, phi, leak, omit,
            univ_rate, taper, bridge_on, pay_lag=pay_lag)
        Need_t = E_t * (1.0 + alpha_admin)

        Avail_t = q_cap * A_eng[t] + land[t]
        draw = repay = 0.0
        if bridge_on and bridge_add > 0:
            if t < bridge_window:
                gap = max(0.0, Need_t - Avail_t)
                draw = min(bridge_add * GDP[t], gap)
                bridge_stock = bridge_stock * (1 + bridge_rate) + draw
            elif bridge_stock > 0:
                bridge_stock *= (1 + bridge_rate)
                repay = min(bridge_stock, bridge_repay * GDP[t])
                bridge_stock -= repay
        bridge_peak = max(bridge_peak, bridge_stock)
        Avail_eff = Avail_t + draw - repay

        # 财政不足时按资源压缩发放（同引擎 TM=min(need,left) 逻辑）
        paid_E = min(E_t, max(0.0, Avail_eff / (1.0 + alpha_admin)))
        admin_t = alpha_admin * paid_E
        burden_t = paid_E + admin_t

        deficit = max(0.0, burden_t - Avail_eff)
        B_rolled = B_gov * (1 + i_arr[t])
        debt_room = max(0.0, D_CAP * GDP[t] - B_rolled)
        financed = min(deficit, debt_room)
        ledger_gap_t = deficit - financed
        B_gov = B_rolled + financed

        delivered = paid_E * (1.0 - leak)
        # combo 实物部分转化效率略低（错配/仓储）×0.9
        if design == 'combo':
            phase_in = min(1.0, t / 10.0) if bridge_on else 1.0
            cash_share = univ_rate * phase_in / (univ_rate * phase_in + 0.30)
            conv = cash_share + 0.9 * (1 - cash_share)
        else:
            conv = 1.0
        trans_c = mu * delivered / LS * conv
        wage_c = w_real[t] * LD[t] / LS
        C_t = wage_c + trans_c

        reach_t = reached_full * (paid_E / E_t) if E_t > 1e-12 else 0.0
        uncovered = max(0.0, LS - reach_t)

        E_arr[t] = E_t; paid[t] = paid_E; admin[t] = admin_t
        burden[t] = burden_t; Avail[t] = Avail_eff
        Omega[t] = Avail_eff / Need_t if Need_t > 1e-12 else np.inf
        C[t] = C_t; reached[t] = reach_t; debt[t] = B_gov / GDP[t]
        bridge[t] = bridge_stock; trans_c_arr[t] = trans_c
        stress[t] = ALPHA_S * uncovered / LS
        unfin[t] = ledger_gap_t; need[t] = Need_t

    # 判据
    omega_min = float(np.min(Omega[1:]))
    minC = float(np.min(C))
    debt_ok = bool(np.max(debt) <= D_CAP + 1e-8)
    over = stress[1:] > STRESS_THRESH
    soc_streak = 0; soc_max = 0
    for x in over:
        soc_streak = soc_streak + 1 if x else 0
        soc_max = max(soc_max, soc_streak)
    social_crash = soc_max >= SOC_PERIOD
    ledger_gap_max = float(np.max(unfin[1:]))
    ledger_ok = ledger_gap_max <= 1e-8

    phase2_success = bool(omega_min >= 1.0 - 1e-12 and minC >= CMIN - 1e-12
                         and debt_ok and not social_crash and ledger_ok)
    coverage_end = float(reached[-1] / LS)
    viable = bool(phase2_success and coverage_end >= 0.80)

    if omega_min < 1.0 - 1e-12:
        gate = 'omega'
    elif minC < CMIN - 1e-12:
        gate = 'econ'
    elif not ledger_ok or not debt_ok:
        gate = 'debt'
    elif social_crash:
        gate = 'social'
    else:
        gate = 'none'

    return dict(
        T=T, GDP=GDP, LD=LD, w_real=w_real, Urem=Urem, cap_inc=cap_inc,
        E_arr=E_arr, paid=paid, admin=admin, burden=burden, Avail=Avail,
        Omega=Omega, C=C, reached=reached, debt=debt, bridge=bridge,
        stress=stress, trans_c=trans_c_arr, need=need,
        omega_min=omega_min, minC=minC, debt_ok=debt_ok,
        social_crash=social_crash, ledger_gap_max=ledger_gap_max,
        phase2_success=phase2_success, viable=viable,
        coverage_end=coverage_end, binding_gate=gate,
        bridge_peak=float(bridge_peak),
        debt_end_over_GDP=float(debt[-1]),
        admin_end_over_GDP=float(admin[-1] / GDP[-1]),
        bill_end_over_GDP=float(paid[-1] / GDP[-1]),
        entitlement_end_over_GDP=float(E_arr[-1] / GDP[-1]),
        A_end_over_GDP=float(Avail[-1] / GDP[-1]),
    )

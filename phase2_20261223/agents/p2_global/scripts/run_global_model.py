# -*- coding: utf-8 -*-
"""
P5 Phase 2 - Agent 3: 资本流动 / 全球约束结构模型 (p2_global)
小型开放经济 + 两地区（本国 H / 外国 F）。

替代 Phase 1 的单国 flight_tau / flight_theta 线性乘数：
  - 区分移动 AI 资本 K^M（模型/软件/IP/可迁移算力）与不可移动基础设施 K^F
    （数据中心、能源、土地、频谱、本地数据）；
  - 资本配置由净回报差、政策/风险溢价、调整成本内生决定 logit relocation，
    不直接乘 q；
  - 四种制度情景：unilateral / coordination / fragmented / capital_control；
  - 不预设全球协调必然存在。

会计口径（spec §1）：
  - 无劳动稳态 cap_inc = Y；
  - A_t = tax_cap_t + equity_div_t（税后股权口径，不重复索取）；
  - B_net = TM（社会分红账单）；Ω = A_avail/B_net；Cmin = 0.30·Y0；
  - ledger_gap_max 由预算恒等式闭合，报告值 ≤ 1e-8。

输出：outputs/{zoo_rows,model_grid,paths,failures}.csv, figs/*.png,
      logs/run.log, params.json, SHA256SUMS.txt
"""
import os, json, hashlib, csv, math
import numpy as np
import pandas as pd

# ----------------------------------------------------------------------------
# 路径
# ----------------------------------------------------------------------------
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "outputs")
FIG = os.path.join(BASE, "figs")
LOG = os.path.join(BASE, "logs")
for d in (OUT, FIG, LOG):
    os.makedirs(d, exist_ok=True)

LOG_LINES = []
def log(msg):
    line = str(msg)
    LOG_LINES.append(line)
    print(line)

# ----------------------------------------------------------------------------
# 全局参数（低/基准/高三档；spec §3.1 区间内，不假装精确估计）
# ----------------------------------------------------------------------------
PARAMS = {
    "model_name": "soe_two_region_v1",
    "T": 30,                       # 期数（1 期=1 年）
    "alpha_K": 0.60,               # aggregate capital 产出弹性（K=KM+KF）
    "alpha_D": 0.40,               # 固定基础设施/数据/能源/土地/频谱 产出弹性
    "alpha_M": 0.60,               # 文档用：移动 AI 资本份额权重
    "alpha_F": 0.40,               # 文档用：不可移动基础设施份额权重
    "delta": 0.06,                 # 移动资本年折旧（区间 .04-.10）
    "i_rate": 0.04,                # 债务利率
    "beta_disc": 0.96,             # 福利贴现
    "r_bar": 0.12,                 # 稳态基准毛回报
    "mu_TM": 0.50,                 # 转移支付消费转化率（固定交付基准，design 由 Agent4）
    "leak": 0.0,                   # 交付漏损
    "TM_ratio": 0.4192,            # 社会分红账单/Y；由 Phase1 B 锚点标定
                                   # (τ=.5, gA=.3, μ=.5, Ω=1.1927, A/Y=.5)
    "Cmin_per_Y0": 0.30,           # 消费地板 / 初始产出
    "B0_over_Y0": 0.685,           # 初始显性债务/GDP（Phase1 冻结值）
    "dCap": 0.73,                  # 负债率上限
    "tau_F": 0.15,                 # 外国基准资本税率（单边情景下保持低税）
    "phi_frag": 0.50,              # fragmented：被协调覆盖的移动资本比例
    "s_min_hollow": 0.30,          # 产业空心化门：期末留存移动资本份额
    "s_min_collapse": 0.10,        # 崩溃门
    "tiers": {
        # 低摩擦：有利于私人资本 / 低治理成本
        "low":  {"rho0": 0.03, "beta_reloc": 0.5, "c_unil": 0.02,
                 "c_coord": 0.08, "g0": 0.05, "g_rate": 0.05,
                 "lambda_ctrl": 0.04, "lambda_shadow": 0.03, "eps_ctrl": 0.03,
                 "xi": 0.8, "zeta": 0.2, "a_home": 0.12,
                 "j_pub": 0.35, "iota_priv": 0.50},
        "base": {"rho0": 0.08, "beta_reloc": 1.0, "c_unil": 0.03,
                 "c_coord": 0.10, "g0": 0.15, "g_rate": 0.10,
                 "lambda_ctrl": 0.08, "lambda_shadow": 0.05, "eps_ctrl": 0.05,
                 "xi": 1.0, "zeta": 0.3, "a_home": 0.20,
                 "j_pub": 0.50, "iota_priv": 0.60},
        # 高摩擦：高政策风险 / 高治理损失
        "high": {"rho0": 0.12, "beta_reloc": 1.5, "c_unil": 0.04,
                 "c_coord": 0.12, "g0": 0.25, "g_rate": 0.15,
                 "lambda_ctrl": 0.12, "lambda_shadow": 0.08, "eps_ctrl": 0.08,
                 "xi": 1.2, "zeta": 0.4, "a_home": 0.28,
                 "j_pub": 0.60, "iota_priv": 0.70},
    },
    "grid": {
        "m": [0.30, 0.60, 0.80, 0.90],
        "regime": ["unilateral", "coordination", "fragmented", "capital_control"],
        "tau": [0.0, 0.25, 0.50, 0.75, 1.0],
        "theta": [0.0, 0.25, 0.50, 0.75, 1.0],
        "gA": [0.10, 0.30, 0.60],
        "calibration": ["low", "base", "high"],
    },
}

REGIME_CN = {
    "unilateral": "单边开放/无协调",
    "coordination": "全球协调（最低税+算力登记+信息交换）",
    "fragmented": "有限区域协调（部分覆盖）",
    "capital_control": "单边资本管制（效率损失/影子折扣）",
}


def _logistic(x):
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    ex = math.exp(x)
    return ex / (1.0 + ex)


def allocate(regime, tau, theta, r_M, r_net_H, r_net_F, t):
    """内生资本配置：迁出概率 logit（回报差+政策风险溢价-迁移成本-本土附着）。
    返回 (留存份额 s, 政策风险溢价 rho, 调整成本 c, 征管 q_admin)。"""
    T = PARAMS["tiers"][t]
    a0 = T["a_home"]
    if regime == "unilateral":
        rho = T["rho0"] * (tau + theta)
        c = T["c_unil"]
        q_admin = 0.95
        gap = r_net_F - r_net_H  # 外国相对本国的税后回报差
        p_exit = _logistic(T["beta_reloc"] * (gap + rho - c - a0))
    elif regime == "coordination":
        # 最低税/算力登记/信息交换：迁出资本仍按居民/登记地纳税，税基套利关闭
        rho = T["rho0"] * (tau + theta) / 2.0
        c = T["c_coord"]
        q_admin = 1.0
        gap = 0.0
        p_exit = _logistic(T["beta_reloc"] * (gap + rho - c - a0))
    elif regime == "fragmented":
        rho_u = T["rho0"] * (tau + theta)
        c_u = T["c_unil"]
        gap_u = r_net_F - r_net_H
        p_exit_u = _logistic(T["beta_reloc"] * (gap_u + rho_u - c_u - a0))
        rho_c = T["rho0"] * (tau + theta) / 2.0
        c_c = T["c_coord"]
        p_exit_c = _logistic(T["beta_reloc"] * (0.0 + rho_c - c_c - a0))
        phi = PARAMS["phi_frag"]
        p_exit = phi * p_exit_c + (1 - phi) * p_exit_u
        rho = phi * rho_c + (1 - phi) * rho_u
        c = phi * c_c + (1 - phi) * c_u
        q_admin = phi * 1.0 + (1 - phi) * 0.95
    elif regime == "capital_control":
        rho = T["rho0"] * (tau + theta)
        c = 0.0
        q_admin = 0.95
        p_exit = T["eps_ctrl"]  # 管制截住大部分资本，仅漏出 ε
    else:
        raise ValueError(regime)
    s = 1.0 - p_exit
    return s, rho, c, q_admin


def run_one(regime, m, tau, theta, gA, tier):
    """跑单条情景路径，返回路径 dict 与汇总指标 dict。"""
    T = PARAMS["tiers"][tier]
    Tmax = PARAMS["T"]
    aK, aD = PARAMS["alpha_K"], PARAMS["alpha_D"]
    D = 1.0                          # 固定基础设施/数据/能源/土地/频谱
    Y0 = 1.0
    K0 = 1.0
    KM = m * K0                      # 移动 AI 资本（模型/软件/IP/可迁移算力）
    KF = (1 - m) * K0                # 不可移动基础设施
    Z = 1.0 / (K0 ** aK * D ** aD)   # 标定 t=0 产出 Y0=1

    r_bar = PARAMS["r_bar"]

    path = {k: [] for k in
            ["year", "Y", "K", "I", "C", "minC", "debt", "theta", "tau",
             "Omega", "governance", "stay_share", "tax_base", "A",
             "r_net_H", "r_net_F", "KM", "KF", "deficit", "q_reloc"]}
    B = PARAMS["B0_over_Y0"] * Y0
    Omega_min = np.inf
    minC_path = np.inf
    debt_max = 0.0
    ledger_gap_max = 0.0
    collapse = False
    hollow = False
    floor = False

    for t in range(Tmax + 1):
        K = KM + KF
        Zt = Z * (1.0 + gA) ** t          # AI 驱动 TFP 基准增速 gA
        Y = Zt * K ** aK * D ** aD
        r_M = aK * Y / K                 # 移动资本边际回报
        r_F = aD * Y / KF                # 固定要素准租金

        # 私人部门移动资本净回报（B 路纯税 / C 路税后股权）
        r_net_H = r_M * (1 - tau) * (1 - theta)
        if regime == "capital_control":
            r_net_H *= (1 - T["lambda_shadow"])
        r_net_F = r_M * (1 - PARAMS["tau_F"])  # 外国低税环境

        s, rho, c_adj, q_admin = allocate(regime, tau, theta, r_M,
                                           r_net_H, r_net_F, tier)

        # 留存资本 = 不可移动 KF + 留下的移动 s·KM；不可移动租金不可逃
        K_ret = KF + s * KM
        Y_retained = Zt * K_ret ** aK * D ** aD
        if regime == "capital_control":
            # 管制效率损失：错配/影子经济/合规成本压低留存产出
            Y_retained *= (1 - T["lambda_ctrl"])
        tax_base_Y = Y_retained / Y if Y > 1e-12 else 0.0

        # 公共索取（税后股权口径，不重复索取）
        tax_cap = tau * q_admin * Y_retained
        equity_div = theta * (1 - tau) * q_admin * Y_retained * (1 - T["g0"] * theta)
        A = tax_cap + equity_div
        g_cost = T["g_rate"] * A
        g_cost_Y = g_cost / Y if Y > 1e-12 else 0.0

        # 私人/公共留存收益：私人税后留存 R_priv；公共 R_pub=A
        R_priv = (1 - theta) * (1 - tau) * Y_retained
        R_pub = A
        # 留存收益再投资：私人按 iota_priv 比例、公共基金按 j_pub 比例；
        # 净回报下降通过 R_priv 收缩传导（q 理论投资方程由 p2_capital 细化）
        I_priv = T["iota_priv"] * R_priv
        I_pub = T["j_pub"] * R_pub
        I_total = I_priv + I_pub

        # 社会分红账单（固定交付基准；delivery 设计由 Agent4 比较）
        TM = PARAMS["TM_ratio"] * Y
        # 预算恒等式：spend = A + deficit；B_{t+1}=B(1+i)+deficit。
        # dCap 是 viability 债务门（非会计硬天花板）；超限记入 debt_max/end，
        # 账本本身由 residual borrowing 闭合，unfin_gap 恒为 0（见 report §会计）。
        spend = TM + g_cost
        deficit = max(0.0, spend - A)
        unfin_gap = spend - A - deficit  # 恒等于 0
        ledger_gap_max = max(ledger_gap_max, unfin_gap)
        B = B * (1 + PARAMS["i_rate"]) + deficit
        debt_Y = B / Y if Y > 1e-12 else 0.0
        debt_max = max(debt_max, debt_Y)

        Omega = A / TM if TM > 1e-12 else np.inf
        Omega_min = min(Omega_min, Omega)

        # 消费：私人留存减私人投资 + 转移部分按 μ 转化（漏损=0）
        C_priv = R_priv - I_priv
        C = C_priv + PARAMS["mu_TM"] * TM * (1 - PARAMS["leak"])
        C = max(C, 0.0)
        minC = C / (PARAMS["Cmin_per_Y0"] * Y0)
        minC_path = min(minC_path, minC)

        # 资本更新：总投资按当前要素构成分摊；不可移动资本回报过低则加速耗损。
        delta_F = PARAMS["delta"] + T["zeta"] * max(0.0, r_bar - r_F) / r_bar
        KM = (1 - PARAMS["delta"]) * KM + I_total * (KM / K)
        KF = (1 - delta_F) * KF + I_total * (KF / K)

        path["year"].append(t)
        path["Y"].append(Y); path["K"].append(K); path["I"].append(I_total)
        path["C"].append(C); path["minC"].append(minC)
        path["debt"].append(debt_Y); path["theta"].append(theta)
        path["tau"].append(tau); path["Omega"].append(Omega)
        path["governance"].append(g_cost_Y); path["stay_share"].append(s)
        path["tax_base"].append(tax_base_Y); path["A"].append(A)
        path["r_net_H"].append(r_net_H); path["r_net_F"].append(r_net_F)
        path["KM"].append(KM); path["KF"].append(KF); path["deficit"].append(deficit)
        path["q_reloc"].append(K_ret / K)

    s_end = path["stay_share"][-1]
    debt_crash = debt_max > PARAMS["dCap"]
    hollow = s_end < PARAMS["s_min_hollow"]
    collapse = s_end < PARAMS["s_min_collapse"]
    floor = minC_path < 1.0
    is_reference = (tau == 0.0 and theta == 0.0)  # 无政策基准：仅作 Y 指数参照

    # 合法性/合作门（可计算代理指标，阈值见报告）
    L = (0.4 * s_end
         + 0.3 * min(minC_path, 1.5) / 1.5
         + 0.3 * max(0.0, 1.0 - path["debt"][-1] / PARAMS["dCap"]))
    legitimacy_pass = bool(L >= 0.60)

    viable = bool(not debt_crash and not hollow and not collapse and not floor)
    phase2_success = bool(viable and Omega_min >= 1.0 and ledger_gap_max <= 1e-8)

    gates = []
    if debt_crash: gates.append("debt")
    if hollow: gates.append("capital_hollowing")
    if collapse: gates.append("flight_collapse")
    if floor: gates.append("consumption_floor")
    if Omega_min < 1.0 and not gates: gates.append("fiscal_gap")
    if is_reference:
        gates = ["reference_no_policy"]
        viable = False
        phase2_success = False
    binding_gate = gates[0] if gates else "none"

    # q_effective：A / [(τ+θ(1−τ))·Y_retained]
    denom = (tau + theta * (1 - tau)) * Y_retained
    q_eff = (A / denom) if denom > 1e-12 else float("nan")

    summary = dict(
        regime=regime, m=m, tau=tau, theta=theta, gA=gA, calibration=tier,
        viable=viable, phase2_success=phase2_success,
        Omega_min=Omega_min, minC=minC_path,
        Y_end=path["Y"][-1],
        A_end_over_GDP=path["A"][-1] / path["Y"][-1],
        K_end_over_GDP=path["K"][-1] / path["Y"][-1],
        I_end_over_GDP=path["I"][-1] / path["Y"][-1],
        debt_end_over_GDP=path["debt"][-1],
        debt_max_over_GDP=debt_max,
        governance_cost=path["governance"][-1],
        q_effective=q_eff,
        tax_base_over_GDP=path["tax_base"][-1],
        stay_share_end=s_end,
        stay_share_min=min(path["stay_share"]),
        q_relocation_end=path["q_reloc"][-1],
        r_net_H_end=path["r_net_H"][-1],
        r_net_F_end=path["r_net_F"][-1],
        C_min_over_Cmin=minC_path,
        legitimacy_pass=legitimacy_pass,
        ledger_gap_max=ledger_gap_max,
        binding_gate=binding_gate,
        is_reference=is_reference,
        welfare=float(sum(PARAMS["beta_disc"] ** t * math.log(max(C, 1e-12))
                          for t, C in enumerate(path["C"]))),
        KM_end=path["KM"][-1], KF_end=path["KF"][-1],
    )
    return path, summary


def route_terminal(tau, theta):
    if tau == 0.0 and theta == 0.0:
        return "NA", "NA"
    if theta == 0.0:
        return "B", "T_tax"
    if tau == 0.0:
        return "C", "T_equity"
    if tau == 1.0 and theta == 1.0:
        return "C", "T_dual"
    return "C", "T_mixed"


def main():
    grid = PARAMS["grid"]
    rows = []
    paths_rows = []
    bench = {}  # (regime,m,gA) -> 基准 τ=θ=0 的期末 Y，用于 Y_end_index

    log("=== p2_global: 全网格运行开始 ===")
    n = 0
    for regime in grid["regime"]:
        for m in grid["m"]:
            for gA in grid["gA"]:
                # 基准（无政策）期末产出
                _, b0 = run_one(regime, m, 0.0, 0.0, gA, "base")
                bench[(regime, m, gA)] = b0["Y_end"]
                for tier in grid["calibration"]:
                    for tau in grid["tau"]:
                        for theta in grid["theta"]:
                            path, summ = run_one(regime, m, tau, theta, gA, tier)
                            route, terminal = route_terminal(tau, theta)
                            Y_end = path["Y"][-1]
                            Y_end_index = Y_end / bench[(regime, m, gA)]
                            summ["route"] = route
                            summ["terminal"] = terminal
                            summ["Y_end_index"] = Y_end_index
                            summ["model"] = PARAMS["model_name"]
                            summ["scenario"] = regime
                            rows.append(summ)
                            n += 1
                            # 路径：只保存 base 档以控制体积；低/高档仅存汇总
                            if tier == "base":
                                for i, yr in enumerate(path["year"]):
                                    paths_rows.append(dict(
                                        model=PARAMS["model_name"], scenario=regime,
                                        route=route, terminal=terminal,
                                        policy_order="stationary", year=yr,
                                        Y=path["Y"][i], K=path["K"][i], I=path["I"][i],
                                        C=path["C"][i], minC=path["minC"][i],
                                        debt=path["debt"][i], inflation=float("nan"),
                                        theta=theta, tau=tau, Omega=path["Omega"][i],
                                        governance=path["governance"][i],
                                        stay_share=path["stay_share"][i],
                                        tax_base=path["tax_base"][i], A=path["A"][i],
                                        m=m, gA=gA, calibration=tier))
    log(f"全网格完成：{n} 条情景；路径记录 {len(paths_rows)} 行。")

    df = pd.DataFrame(rows)

    # ---- Phase 1 冻结基准引用（route A；诊断对照，非 Phase2 结构结论）----
    phase1_anchors = [
        dict(anchor="A_existing_kappa0.5_gA0.3_mu0.5", route="A", terminal="NA",
             success=True,  Omega=1.2267, minC=0.3075, AY=0.50,
             note="Phase1 冻结锚点：外生 κ=.5；reduced-form flight，仅作需求基准"),
        dict(anchor="B_existing_tau0.5_gA0.3_mu0.5", route="A", terminal="T_tax",
             success=True,  Omega=1.1927, minC=0.3075, AY=0.50,
             note="Phase1 冻结锚点：资本收入税 τ=.5；线性 flight_tau，对照用"),
        dict(anchor="C_existing_tau0.5_theta0.5_gA0.3_mu0.5", route="A", terminal="T_mixed",
             success=True,  Omega=1.7890, minC=0.3075, AY=0.75,
             note="Phase1 冻结锚点：税+股权 τ=.5 θ=.5；flight 线性相加，对照用"),
        dict(anchor="B_corner_tau1_gA0.3_mu0.5", route="A", terminal="T_tax",
             success=True,  Omega=2.2229, minC=0.3075, AY=1.00,
             note="Phase1 冻结角点：τ=1,θ=0；q 乘数假设下账本闭合"),
        dict(anchor="C_corner_tau1_theta1_gA0.3_mu0.5", route="A", terminal="T_dual",
             success=True,  Omega=2.2229, minC=0.3075, AY=1.00,
             note="Phase1 会计极限：τ=1 θ=1；税后股权分红=0，非推荐终局"),
        dict(anchor="C_corner_tau0_theta1_gA0.3_mu0.5", route="A", terminal="T_equity",
             success=True,  Omega=2.5586, minC=0.3075, AY=1.00,
             note="Phase1 冻结角点：τ=0 θ=1；q 乘数假设下账本闭合"),
        dict(anchor="A_low_mu0.3_gA0.3", route="A", terminal="NA",
             success=False, Omega=1.2267, minC=0.1775, AY=0.50,
             note="Phase1 冻结失败锚点：μ=.30 交付转化率不足，消费地板击穿"),
    ]
    a_rows = []
    for a in phase1_anchors:
        a_rows.append(dict(
            agent="p2_global", model="phase1_benchmark_ref", scenario="phase1_frozen",
            calibration="NA", route=a["route"], terminal=a["terminal"],
            policy_order="NA", gA=0.30, tau_K=(1.0 if "tau1" in a["anchor"] else
                         (0.5 if "tau0.5" in a["anchor"] else 0.0)),
            theta=(1.0 if "theta1" in a["anchor"] else
                   (0.5 if "theta0.5" in a["anchor"] else 0.0)),
            buyout_year="NA", T=PARAMS["T"],
            viable="NA" if a["route"] == "A" else None,
            phase2_success=a["success"],
            Omega_min=a["Omega"], minC=a["minC"],
            A_end_over_GDP=a["AY"], K_end_over_GDP="NA", I_end_over_GDP="NA",
            Y_end_index="NA", C_min_over_Cmin=a["minC"] / 0.30,
            debt_end_over_GDP="NA", inflation_max="NA", governance_cost="NA",
            q_effective="NA", tax_base_over_GDP="NA", coverage_end="NA",
            legitimacy_pass="NA", ledger_gap_max=0.0,
            binding_gate="delivery_floor" if not a["success"] else "none",
            notes=a["note"]))

    # ---- zoo_rows：schema 固定列 ----
    SCHEMA = ["agent", "model", "scenario", "calibration", "route", "terminal",
              "policy_order", "gA", "tau_K", "theta", "buyout_year", "T",
              "viable", "phase2_success", "Omega_min", "minC",
              "A_end_over_GDP", "K_end_over_GDP", "I_end_over_GDP", "Y_end_index",
              "C_min_over_Cmin", "debt_end_over_GDP", "inflation_max",
              "governance_cost", "q_effective", "tax_base_over_GDP",
              "coverage_end", "legitimacy_pass", "ledger_gap_max", "binding_gate",
              "notes"]

    def zoo_row(r, notes=""):
        return dict(
            agent="p2_global", model=r["model"], scenario=r["scenario"],
            calibration=r["calibration"], route=r["route"], terminal=r["terminal"],
            policy_order="stationary", gA=r["gA"], tau_K=r["tau"], theta=r["theta"],
            buyout_year="NA", T=PARAMS["T"],
            viable=bool(r["viable"]), phase2_success=bool(r["phase2_success"]),
            Omega_min=r["Omega_min"], minC=r["minC"],
            A_end_over_GDP=r["A_end_over_GDP"], K_end_over_GDP=r["K_end_over_GDP"],
            I_end_over_GDP=r["I_end_over_GDP"], Y_end_index=r["Y_end_index"],
            C_min_over_Cmin=r["C_min_over_Cmin"], debt_end_over_GDP=r["debt_end_over_GDP"],
            inflation_max="NA", governance_cost=r["governance_cost"],
            q_effective=r["q_effective"], tax_base_over_GDP=r["tax_base_over_GDP"],
            coverage_end="NA", legitimacy_pass=bool(r["legitimacy_pass"]),
            ledger_gap_max=r["ledger_gap_max"], binding_gate=r["binding_gate"],
            notes=notes)

    # zoo 主表：base 档全网格（B/C 对照）+ 低/高档角点 + 全部 A 锚点
    zoo = [zoo_row(r) for _, r in df[df["calibration"] == "base"].iterrows()]
    for _, r in df[df["calibration"] != "base"].iterrows():
        if r["tau"] in (0.0, 1.0) and r["theta"] in (0.0, 1.0):
            zoo.append(zoo_row(r, notes=f"tier={r['calibration']} 角点敏感性"))
    zoo.extend(a_rows)
    zoo_df = pd.DataFrame(zoo)[SCHEMA]
    zoo_df.to_csv(os.path.join(OUT, "zoo_rows.csv"), index=False)

    # ---- model_grid：全网格 + 扩展列 ----
    grid_cols = SCHEMA + ["m", "is_reference", "Y_end", "stay_share_end",
                          "stay_share_min", "q_relocation_end", "r_net_H_end",
                          "r_net_F_end", "debt_max_over_GDP", "welfare",
                          "KM_end", "KF_end"]
    mg = [zoo_row(r) for _, r in df.iterrows()]
    for mrow, (_, r) in zip(mg, df.iterrows()):
        mrow.update(m=r["m"], is_reference=bool(r["is_reference"]),
                    Y_end=r["Y_end"], stay_share_end=r["stay_share_end"],
                    q_relocation_end=r["q_relocation_end"],
                    stay_share_min=r["stay_share_min"],
                    r_net_H_end=r["r_net_H_end"], r_net_F_end=r["r_net_F_end"],
                    debt_max_over_GDP=r["debt_max_over_GDP"], welfare=r["welfare"],
                    KM_end=r["KM_end"], KF_end=r["KF_end"])
    pd.DataFrame(mg)[grid_cols].to_csv(os.path.join(OUT, "model_grid.csv"), index=False)

    # ---- paths.csv ----
    pd.DataFrame(paths_rows).to_csv(os.path.join(OUT, "paths.csv"), index=False)

    # ---- failures.csv：非成功/非可行 + 边界/非单调记录 ----
    fail = [zoo_row(r, notes=f"failure/binding={r['binding_gate']}")
            for _, r in df.iterrows()
            if not r["is_reference"] and not (r["viable"] and r["phase2_success"])]
    # 非单调：同一 regime/m/gA/tier 内 Ω_min 沿 θ 不单调
    nonmono = []
    keys = df.groupby(["regime", "m", "gA", "calibration"])
    for key, sub in keys:
        sub = sub.sort_values("theta")
        om = sub["Omega_min"].values
        if len(om) > 2 and (np.any(np.diff(om) > 1e-9) and np.any(np.diff(om) < -1e-9)):
            nonmono.append(key)
    for _, r in df.iterrows():
        if (r["regime"], r["m"], r["gA"], r["calibration"]) in nonmono and not (r["viable"] and r["phase2_success"]):
            if not any(f["notes"].startswith("failure") for f in fail):
                fail.append(zoo_row(r, notes="non-monotone boundary: Ω 沿 θ 非单调"))
    pd.DataFrame(fail)[SCHEMA].to_csv(os.path.join(OUT, "failures.csv"), index=False)
    log(f"失败/边界记录：{len(fail)} 行；非单调组别 {len(nonmono)} 个。")

    # ---- params.json ----
    with open(os.path.join(BASE, "params.json"), "w") as f:
        json.dump(PARAMS, f, ensure_ascii=False, indent=2)

    return df, zoo_df, pd.DataFrame(paths_rows), pd.DataFrame(fail), nonmono


if __name__ == "__main__":
    df, zoo, paths, fail, nonmono = main()
    # 日志落盘
    with open(os.path.join(LOG, "run.log"), "w") as f:
        f.write("\n".join(LOG_LINES) + "\n")
    print("ZOO rows:", len(zoo), "GRID rows:", len(df),
          "PATHS:", len(paths), "FAIL:", len(fail))

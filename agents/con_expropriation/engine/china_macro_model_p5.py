# -*- coding: utf-8 -*-
"""
中国版宏观接管模型（包装引擎版）—— 国企蓄水池 + 以工代赈 + 债务/土地财政门
=====================================================================
本脚本是项目 1 的独立、可复跑原型。它不修改投稿引擎，只读加载权威引擎
double_task_sim_unified.py：

  * 基准制度（none/transfer/workfare）直接调用 unified.simulate_unified，使用
    权威参数（wP_mode="fixed", wage_slack="market"），数字与投稿引擎完全一致。
  * 中国版 simulate_china 逐行对照 unified，仅替换财政分配块为双通道
    （ES 国企软预算 + EW 以工代赈）并加入土地收入、显性/隐性债务上限。
  * 关键校验 test_parity：把中国参数退化（无国企、无软预算、无土地、无显性
    赤字、单通道、fixed 工资），断言 simulate_china 与引擎 full-absorption
    逐数组一致，证明财政重写未引入偏差。

确定性总量切换系统，参数为显式设定，未做估计。

Plan A（2026-12-20 并入）— 配给账户净成本覆盖口径（ration-account net-cost coverage）:
  * 旧口径把毛账单 B = w_S·ES + w_W·EW + TM 与 A^avail = κ·Y^tot 相比求覆盖率；
    毛账单把国企产出自融资 Y^S 与软信贷 soft_credit 覆盖的部分也算成缺口，属重复记账。
  * Plan A 净账单 B_net = es_fiscal + w_W·EW + TM，其中
    es_fiscal = loss_es - soft_credit = 国企工资账单 - 产出自融资 - 软信贷；
    可征用 A_avail = κ·Y_t（与预算 A_t=κY_t 同基，不再用 Y^tot）；Ω_t = A_avail/B_net
    （B_net <= 1e-12 记 +inf；桥接净提款并入 A_avail）。
  * phase2_success 改按 Plan A 判据：Ω_t>=1（t>=1）+ minC>=Cmin + 无债务崩 + 无社会崩；
    旧毛口径判据保留为 phase2_success_gross（cov_actual 仅作描述性诊断）。
    其余方程（mu_TM、工赈产出、征管效率、标定参数）一律未动。
=====================================================================
"""
import os
import importlib.util
import numpy as np

OUT = os.path.dirname(os.path.abspath(__file__))
OUTPUTS = os.path.join(OUT, 'outputs')
os.makedirs(OUTPUTS, exist_ok=True)

# ---- 加载随项目归档的引擎（自包含，不依赖外部路径）----
SIMDIR = os.path.join(OUT, 'engine')
_spec = importlib.util.spec_from_file_location(
    'unified', os.path.join(SIMDIR, 'double_task_sim_unified.py'))
unified = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(unified)
sigmoid = unified.sigmoid


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


class ChinaParams(unified.Params):
    def __init__(self, **kw):
        super().__init__(**kw)
        # 中国制度增量（显式 model setting）
        self.sCap = 0.0           # P5 主基准：彻底去工作化，国企蓄水池关闭（P4 parity 可显式设 .12）
        # 国企 TFP 折价：内生状态（初始锚定 IMF/WB 约 30%）
        self.chi_endog = True     # 开关：True=内生学习/僵尸化，False=固定 chi_S0
        self.chi_S0 = 0.30        # 初始/固定折价（国企人均生产率比私企低约 30%）
        self.chi_floor = 0.10     # 学习曲线可达的长期下限（保留结构性差距）
        self.chi_learn = 0.10     # 学习收敛速率（在岗经验积累）
        self.chi_zom = 0.08       # 僵尸化系数（软预算依赖使折价恶化）
        self.chi_max = 0.60       # 折价上限（clamp）
        # D1 深化：折价动态的两种口径
        # 'simple'＝旧式（mean reversion + 绝对僵尸增量，向后兼容）
        # 'experience'＝经验学习曲线 + 有界软依赖正反馈（理论化增强，可分析增益）
        self.chi_model = 'simple'
        self.chi_learn_x = 1.0    # 经验对学习速率的调节强度
        self.x_max = 2.0          # 累积在岗经验上限（组织学习饱和）
        self.zombie_persist = 3   # D2 僵尸判定的持续期（对标 OECD persistent 口径）
        self.wS = 0.80            # 国企工资（fixed 常数，低于市场、低工资高福利）
        self.wS_anchor = False    # 动态工资锚定：wS 按上一期国企人均产出调整（硬预算企业化）
        self.softRatio = 0.50     # ES 账单中软信贷可承担比例
        self.hCap = 0.05          # 公共就业专项新增软信贷上限，非全部 LGFV 债务估计
        self.i_soft = 0.04        # 软信贷利率（城投综合融资现实约 4.1-4.7%，债券口径 2.7%）
        self.h_amort = 0.10       # 软信贷每期摊销率（偿还占用一般预算）
        # E1：可征税资本/AGI 收益捕获率随自动化份额下降；新税种补偿侵蚀
        # tax_capture = 1 - tax_capture_erosion * (1-tax_replacement) * It/Nt
        # 默认 erosion=0，严格退回既有资本所得税口径；两者均为情景参数而非估计值。
        self.tax_capture_erosion = 0.0
        self.tax_replacement = 0.0
        # AI 租金税（情景参数）：对自动化任务对应的资本收入所征的专项附加税，默认 0
        self.ai_levy = 0.0
        self.wW = 0.85            # 以工代赈工资（fixed 常数，沿用工赈 0.85）
        self.land0 = 0.036        # 初始土地出让收入/GDP（2024 实测 3.6%，历史峰值 7.6%）
        self.landDecay = 0.03     # 土地收入年下降率（情景）
        self.B_gov0 = 0.685       # 初始显性债务/GDP（国债+地方法定 96 万亿，2025 约 68.5%）
        self.dCap = 0.73          # 负债率上限 B/GDP（经验锚点：2025 约 73%）
        self.gamma_S = 4.0        # 国企 -> 再附着 log-odds
        self.gamma_W = 4.5        # 以工代赈 -> 再附着 log-odds
        # 第二阶段配给：AGI 剩余的政府可征用比例（税收/国有化/AGI 税调配能力）
        self.approp_rate = 0.50   # 总产出中实际可用于配给的比例
        # ===== P5 公共融资与过渡扩展（全部为显式 model setting）=====
        # financing_mode:
        #   'kappa' = P4 外生可征用比例 κY（A 路诊断；tax/levy 仍按 P4 保留）
        #   'tax'   = A_t = τ^K·capture·cap_inc + AI levy（B 路；替代 P4 tax+levy+κY）
        #   'equity'= A_t = τ^K·q·cap_inc + θ(1-τ^K)·q·cap_inc + AI levy（C 路）
        self.financing_mode = 'kappa'
        self.tau_K = 0.15         # 资本收入税率 τ^K（0–1；P5 扫描）
        self.theta = 0.0          # 公共股权/国有资本份额 θ（0–1；P5 扫描）
        self.theta_max = 1.0      # θ 硬上限；理想上界=1，真实情景可下调
        self.eta_theta = 0.0      # 公共股权对增长的额外抑制（0=无，C 路情景）
        self.gov_loss = 0.0       # 国有股权治理效率损失（对股权分红乘数，0=无）
        self.flight_tau = 0.0     # 资本外逃/税基侵蚀对 τ^K 的线性弹性
        self.flight_theta = 0.0   # 资本外逃/税基侵蚀对 θ 的线性弹性
        self.tau_ref = 0.15       # 外逃响应的参考税率
        self.theta_ref = 0.0      # 外逃响应的参考股权比例
        self.transfer_design = 'existing'  # 'existing' = P4 phi 规则；'universal' = 全民社会分红
        self.univ_rate = 0.30     # universal design 下每期每人分红（相对 w 的比例）
        self.transfer_leakage = 0.0  # 配给交付漏损/行政损耗：仅降低消费转化，不减少账单
        self.coverage_omit = 0.0     # 覆盖遗漏率：降低被视为已安置的转移领取者
        self.approp_rate_path = None # 可选 A 路 κ 路径
        self.tau_K_path = None    # 可选 np.array 长度 T；过渡路径
        self.theta_path = None
        self.sCap_path = None
        self.trans_share_path = None
        # P4：配给交付通道组合。trans_share = 国企蓄水池之后的剩余失业中
        # 走纯转移（现金配给）的比例；0 = 全部走以工代赈（CE rev16 基线）。
        self.trans_share = 1.0    # P5 主基准：全部配给走现金转移/社会分红
        # P4：是否把 AGI 可征用剩余真正接进预算（approp_rate * GDP 每期可动用）。
        # False = 旁路核算（CE rev16 口径，只算覆盖率）；True = 进入一般预算，
        # 可支付国企亏损、工赈工资和现金转移。
        self.ration_finance = True   # P5 主基准：配给预算进一般预算
        # P4 E6 桥接借款变体：把"配给先铺、AGI 剩余后到"的早期时间差（t≈6–8）
        # 用临时借款垫上，事后从配给预算偿还。
        # t < bridge_window 每期可额外动用 bridge_add*GDP[t]；t >= bridge_window
        # 每期最多偿还 bridge_repay*GDP[t]，存量按 bridge_rate 计息。
        # 覆盖口径开关：'total'=现行（AGI 总产出=GDP+Y_S），'gdp'=与预算同基（GDP）
        self.cov_base = 'total'
        self.budget_base = 'gdp'
        self.bridge_add = 0.0
        self.bridge_window = 10
        self.bridge_rate = 0.04
        self.bridge_repay = 0.05
        # P4 修订：按需提取模式（仅当覆盖账单存在缺口时提款，上限 bridge_add*GDP）
        self.bridge_ondemand = False
        self.bridge_gap_vec = None
        # D3 深化：公共就业挤出、工赈污名与锁定（默认全 0，向后兼容）
        self.crowd_elasticity = 0.0  # 有符号约化外部效应：正=挤出，负=挤入
        self.crowd_elasticity_S = None  # None=沿用共同系数；可分设国企通道
        self.crowd_elasticity_W = None  # None=沿用共同系数；可分设工赈通道
        self.stigma_rate = 0.0       # 工赈污名/人力资本折旧强度（再就业概率折损）
        self.spell_decay = 0.8       # 工赈参与状态的记忆衰减（锁定记忆，stigma=0 时无影响）
        for k, v in kw.items():
            setattr(self, k, v)
        # τ^K alias: allow either tau= or tau_K= at construction
        if 'tau_K' in kw:
            self.tau = float(self.tau_K)
        else:
            self.tau_K = float(self.tau)
        if 'sCap' not in kw:
            self.sCap = 0.0
        if 'trans_share' not in kw:
            self.trans_share = 1.0


def simulate_china(par):
    """逐行对照 unified.simulate_unified，仅财政块为中国双通道。"""
    T = par.T
    It = np.zeros(T); Nt = np.zeros(T); nlab = np.zeros(T)
    LD = np.zeros(T); sL = np.zeros(T)
    GDP = np.zeros(T); cap_inc = np.zeros(T); tax = np.zeros(T); levy = np.zeros(T)
    auto_task_share = np.zeros(T); tax_capture = np.ones(T)
    P = np.zeros(T); D = np.zeros(T); C = np.zeros(T); pi = np.zeros(T)
    phi = np.zeros(T); u = np.zeros(T); i_arr = np.zeros(T); rd = np.zeros(T)
    b = np.zeros(T); w_real = np.zeros(T); omega_arr = np.zeros(T)
    wP_arr = np.zeros(T)
    wS_arr = np.zeros(T)
    wS_arr[0] = par.wS
    EP = np.zeros(T); Urem = np.zeros(T); TM = np.zeros(T)
    Eplan = np.zeros(T); shortfall = np.zeros(T); cap_share = np.zeros(T)
    skill = np.zeros(T); stress = np.zeros(T); net_b_arr = np.zeros(T)
    unfin_gap = np.zeros(T)
    # 中国双通道与财政
    ES = np.zeros(T); EW = np.zeros(T)
    B_gov = np.zeros(T); H_debt = np.zeros(T); land = np.zeros(T)
    deficit = np.zeros(T); soft_credit = np.zeros(T)
    # Plan A 配给账户净成本口径：es_fiscal（国企净预算亏损）、B_net（净账单）、A_avail（可征用）、Ω（净成本覆盖比）
    es_fiscal_arr = np.zeros(T); B_net_arr = np.zeros(T)
    A_avail_arr = np.zeros(T); Omega_arr = np.zeros(T)
    # P5：统一公共索取/财政账本
    A_t_arr = np.zeros(T)          # 当期公共索取/资本融资 A_t
    tax_cap_arr = np.zeros(T)      # τ^K·q·cap_inc（仅报告；tax/equity 下已包含在 A_t）
    equity_div_arr = np.zeros(T)   # θ(1-τ^K)q·cap_inc·治理因子
    Gamma_total_arr = np.zeros(T)  # 总公共资源 = A_t + land + explicit_room (+bridge)
    theta_eff_arr = np.zeros(T)
    tau_eff_arr = np.zeros(T)
    sCap_eff_arr = np.zeros(T)
    trans_share_eff_arr = np.zeros(T)
    # 国企生产块：内生 TFP 折价、国企产出、效率损失、含国企的总 GDP
    chi_S_arr = np.zeros(T)
    Y_S = np.zeros(T); eff_loss = np.zeros(T); GDP_total = np.zeros(T)
    # D1 深化：累积在岗经验、反馈/学习临界比率
    experience = np.zeros(T); loop_gain = np.zeros(T)
    # D2：经营现金流覆盖率、软依赖度、僵尸标记、软依赖饱和、软债上限触顶
    coverage = np.zeros(T); soft_dep_arr = np.zeros(T)
    zombie_flag = np.zeros(T); soft_sat = np.zeros(T); hcap_hit = np.zeros(T)
    chi_S_arr[0] = par.chi_S0
    # 第二阶段（配给通道化）：AGI 剩余、配给覆盖率、就业/转移通道、就业依赖度
    AGI_surplus = np.zeros(T)
    available_ration = np.zeros(T)
    bridge_stock = 0.0; bridge_peak = 0.0
    bridge_stock_path = np.zeros(T); bridge_interest_total = 0.0
    cov_floor = np.zeros(T); cov_actual = np.zeros(T)
    ration_work = np.zeros(T); ration_transfer = np.zeros(T)
    work_ration_share = np.zeros(T); tm_recipients = np.zeros(T)
    # D3：挤出岗位、工赈参与状态（锁定记忆）、净公共就业效应
    crowd_out = np.zeros(T); wf_spell = np.zeros(T); net_EP = np.zeros(T)

    def _path_val(arr, t, default):
        return float(arr[t]) if arr is not None and t < len(arr) else float(default)

    def _theta_eff(x):
        return min(max(float(x), 0.0), float(par.theta_max))

    def _capture(tau_t, theta_t, auto_share_t):
        q0 = 1.0 - par.tax_capture_erosion * (1.0 - par.tax_replacement) * auto_share_t
        flight = (1.0 - par.flight_tau * max(0.0, tau_t - par.tau_ref)
                  - par.flight_theta * max(0.0, theta_t - par.theta_ref))
        return clamp(q0 * max(0.0, flight), 0.0, 1.0)

    It[0], Nt[0], nlab[0] = par.I0, par.N0, par.N0 - par.I0
    LD[0] = par.LS * clamp(nlab[0] / Nt[0], 0, 1)
    sL[0] = LD[0] / par.LS
    GDP[0] = 1.0
    GDP_total[0] = 1.0
    P[0], D[0] = par.P0, par.D0 * par.P0
    w_real[0] = 1.0
    wP_arr[0] = par.wP
    omega_arr[0] = par.omega0
    phi[0] = par.phi_base
    u[0] = 1 - LD[0] / par.LS
    EP[0] = 0.0
    Urem[0] = u[0] * par.LS
    tau0 = _path_val(par.tau_K_path, 0, par.tau_K)
    theta0 = _theta_eff(_path_val(par.theta_path, 0, par.theta))
    if par.financing_mode == 'tax':
        theta0 = 0.0
    sCap0 = _path_val(par.sCap_path, 0, par.sCap)
    ts0 = _path_val(par.trans_share_path, 0, par.trans_share)
    if par.transfer_design == 'universal':
        tm_n0 = par.LS
        tm_need0 = par.univ_rate * par.w * tm_n0
    else:
        tm_n0 = (ts0 * Urem[0]) if ts0 > 0 else Urem[0]
        tm_need0 = phi[0] * par.w * tm_n0
    TM[0] = tm_need0
    tm_recipients[0] = min(Urem[0], tm_n0)
    Eplan[0] = wP_arr[0] * EP[0] + TM[0]
    cap_inc[0] = max(0.0, GDP[0] - w_real[0] * LD[0])
    auto_task_share[0] = clamp(It[0] / Nt[0], 0.0, 1.0)
    tax_capture[0] = _capture(tau0, theta0, auto_task_share[0])
    tax_cap_arr[0] = tau0 * cap_inc[0] * tax_capture[0]
    tax[0] = tax_cap_arr[0]
    levy[0] = par.ai_levy * auto_task_share[0] * cap_inc[0]
    if par.financing_mode == 'equity':
        equity_div_arr[0] = theta0 * (1.0 - tau0) * tax_capture[0] * cap_inc[0] * (1.0 - par.gov_loss * theta0)
    else:
        equity_div_arr[0] = 0.0
    if par.financing_mode == 'kappa':
        A_t_arr[0] = par.approp_rate * GDP[0]
    else:
        A_t_arr[0] = tax_cap_arr[0] + equity_div_arr[0] + levy[0]
    tau_eff_arr[0] = tau0; theta_eff_arr[0] = theta0
    sCap_eff_arr[0] = sCap0; trans_share_eff_arr[0] = ts0
    cap_share[0] = 1.0
    skill[0] = (LD[0] + EP[0] + Urem[0] * (1 - par.delta_skill)) / par.LS
    stress[0] = par.alpha_s * (Urem[0] / par.LS)
    C[0] = w_real[0] * LD[0] + wP_arr[0] * EP[0] + par.mu_TM * TM[0] * (1.0 - par.transfer_leakage)
    b[0] = D[0] / P[0]
    ell0 = np.log(par.omega0 / (1.0 - par.omega0))
    # P5：允许 τ^K/θ 路径；常数参数时 g_cum[t]=(1+g_eff)^t 与 P4 完全一致
    g_cum = np.ones(T)
    for _t in range(1, T):
        _tau_t = _path_val(par.tau_K_path, _t, par.tau_K)
        _theta_t = _theta_eff(_path_val(par.theta_path, _t, par.theta))
        if par.financing_mode == 'tax':
            _theta_t = 0.0
        _g = par.gG * (1.0 - par.eta * _tau_t - par.eta_theta * _theta_t)
        g_cum[_t] = g_cum[_t - 1] * max(0.0, 1.0 + _g)
    cap_path = par.A0 * (1.0 + par.gA) ** np.arange(T)
    B_gov[0] = par.B_gov0
    land[0] = par.land0
    zom_streak = 0

    for t in range(1, T):
        tau_t = _path_val(par.tau_K_path, t, par.tau_K)
        theta_t = _theta_eff(_path_val(par.theta_path, t, par.theta))
        if par.financing_mode == 'tax':
            theta_t = 0.0
        sCap_t = _path_val(par.sCap_path, t, par.sCap)
        ts_t = _path_val(par.trans_share_path, t, par.trans_share)
        appr_t = _path_val(par.approp_rate_path, t, par.approp_rate)
        # ---- 复职：Gamma 按双通道（ES/EW），挤出打折，工赈污名负向项 ----
        # D3：公共岗位的再附着收益按 (1-crowd_elasticity) 折减；长期工赈通过
        # wf_spell 产生污名，压低再就业概率。默认参数为 0 时与引擎完全一致。
        rho_S = (par.crowd_elasticity if par.crowd_elasticity_S is None
                 else par.crowd_elasticity_S)
        rho_W = (par.crowd_elasticity if par.crowd_elasticity_W is None
                 else par.crowd_elasticity_W)
        Gamma = (((par.gamma_S * ES[t - 1] * (1.0 - rho_S)
                   + par.gamma_W * EW[t - 1] * (1.0 - rho_W)) / par.LS)
                 + par.gamma_TM * TM[t - 1] / (par.w * par.LS)
                 + par.gamma_R * par.retrain * skill[t - 1]
                 - par.stigma_rate * wf_spell[t - 1])
        g_t = np.log(cap_path[t] / par.A0)
        omega_t = sigmoid(ell0 + Gamma - par.beta_A * g_t)
        omega_arr[t] = omega_t

        cap = cap_path[t]
        Sh = par.S0 * max(0.0, 1.0 - par.lambda_h * (It[t - 1] / Nt[t - 1]))
        dN = par.kappa_N_h * Sh + par.kappa_N_AI * cap * par.M0
        dI_auto_gross = par.kappa_I * cap
        eff = clamp(omega_t * skill[t - 1], 0.0, 1.0)
        dN_L = eff * dN
        dN_AI = (1.0 - eff) * dN
        dI_auto = min(dI_auto_gross, nlab[t - 1] + dN_L)
        Nt[t] = Nt[t - 1] + dN
        It[t] = It[t - 1] + dN_AI + dI_auto
        nlab[t] = max(0.0, Nt[t] - It[t])
        LD[t] = par.LS * clamp(nlab[t] / Nt[t], 0, 1)
        sL[t] = LD[t] / par.LS
        u[t] = 1 - LD[t] / par.LS
        unemployed = u[t] * par.LS

        # fixed 工资口径（与权威 parity 配置一致）
        slack = u[t]
        w_real[t] = max(0.35, w_real[t - 1] *
                        (1 + par.gW - par.lambda_w * slack))
        if par.wS_anchor:
            # 硬预算企业化：国企工资锚定上一期人均产出，工资随可实现产出调整
            wS_t = (1.0 - chi_S_arr[t - 1]) * w_real[t - 1]
        else:
            wS_t = par.wS
        wW_t = par.wW
        wS_arr[t] = wS_t
        wP_arr[t] = wW_t

        # 国企 TFP 折价内生：学习曲线（向下限收敛）对软预算僵尸化（依赖度恶化）
        if par.chi_endog:
            if ES[t - 1] > 0:
                bill_prev = wS_arr[t - 1] * ES[t - 1]
                soft_dep = (soft_credit[t - 1] / bill_prev
                            if bill_prev > 0 else 0.0)
                if par.chi_model == 'experience':
                    # 经验学习：在岗经验按国企就业密度累积，组织学习饱和
                    experience[t] = clamp(
                        experience[t - 1] + ES[t - 1] / par.LS,
                        0.0, par.x_max)
                    # 学习速率随经验成熟：经验不足学得慢，成熟后稳定在 chi_learn
                    a_L = par.chi_learn * (0.5 + 0.5 * experience[t]
                                           / par.x_max)
                    learn = a_L * (par.chi_floor - chi_S_arr[t - 1])
                    # 软依赖正反馈：固定尺度有界，不随折价自我削弱
                    zom = (par.chi_zom * soft_dep
                           * (par.chi_max - par.chi_floor))
                    chi_t = chi_S_arr[t - 1] + learn + zom
                else:
                    chi_t = (chi_S_arr[t - 1]
                             + par.chi_learn * (par.chi_floor - chi_S_arr[t - 1])
                             + par.chi_zom * soft_dep)
                chi_S_arr[t] = clamp(chi_t, 0.0, par.chi_max)
            else:
                chi_S_arr[t] = chi_S_arr[t - 1]
                experience[t] = experience[t - 1]
        else:
            chi_S_arr[t] = par.chi_S0

        # 土地财政（外生下降）
        land[t] = par.land0 * (1.0 - par.landDecay) ** t

        ud = u[max(0, t - par.d)]
        phi[t] = min(par.phi_max, par.phi_base + par.resp * max(0.0, ud))

        # 产出（先于财政块，供债务空间计算；与引擎一致）
        disp = (It[t] - par.I0) / par.N0
        GDP[t] = g_cum[t] * (1 + par.gDisp * disp)
        cap_inc[t] = max(0.0, GDP[t] - w_real[t - 1] * LD[t])
        auto_task_share[t] = clamp(It[t] / Nt[t], 0.0, 1.0)
        tax_capture[t] = _capture(tau_t, theta_t, auto_task_share[t])
        tax_cap_arr[t] = tau_t * cap_inc[t] * tax_capture[t]
        tax[t] = tax_cap_arr[t]
        levy[t] = par.ai_levy * auto_task_share[t] * cap_inc[t]
        if par.financing_mode == 'equity':
            equity_div_arr[t] = (theta_t * (1.0 - tau_t) * tax_capture[t] * cap_inc[t]
                                 * (1.0 - par.gov_loss * theta_t))
        else:
            equity_div_arr[t] = 0.0
        if par.financing_mode == 'kappa':
            A_t_arr[t] = appr_t * GDP[t]
        else:
            A_t_arr[t] = tax_cap_arr[t] + equity_div_arr[t] + levy[t]
        tau_eff_arr[t] = tau_t; theta_eff_arr[t] = theta_t
        sCap_eff_arr[t] = sCap_t; trans_share_eff_arr[t] = ts_t

        # ========= 中国双通道财政块（唯一替换引擎的部分）=========
        B_rolled = B_gov[t - 1] * (1 + i_arr[t - 1])
        H_rolled = H_debt[t - 1] * (1 + par.i_soft)
        # 旧软信贷摊销，占用一般预算（软预算不是免费午餐）
        h_repay = par.h_amort * H_rolled
        # 显性债务空间：dCap 硬约束（按当期 GDP）
        explicit_room = max(0.0, (par.dCap - B_rolled / GDP[t]) * GDP[t])
        # 一般公共预算：上一期税（沿用引擎时点）+ 土地 + 显性债务空间，先还软债
        # P4：ration_finance=True 时，AGI 可征用剩余按 approp_rate * GDP[t]
        # 作为当期配给预算进入一般预算（税收等收入照常并存）。
        _bbase = (GDP_total[t - 1] if par.budget_base == 'total_lag' else GDP[t])
        ration_budget = (par.approp_rate * _bbase
                         if (par.ration_finance and par.financing_mode == 'kappa') else 0.0)
        # E6 桥接借款：仅 ration_finance 下启用，默认 bridge_add=0 时完全不动
        bridge_draw_t = 0.0; bridge_repay_t = 0.0
        if par.bridge_add > 0.0 and par.ration_finance:
            if t < par.bridge_window:
                if par.bridge_ondemand:
                    _gv = par.bridge_gap_vec
                    _gap = float(_gv[t]) if (_gv is not None and t < len(_gv)) else 0.0
                    bridge_draw_t = min(par.bridge_add * GDP[t], max(0.0, _gap))
                else:
                    bridge_draw_t = par.bridge_add * GDP[t]
                bridge_interest_total += bridge_stock * par.bridge_rate
                bridge_stock = bridge_stock * (1.0 + par.bridge_rate) + bridge_draw_t
            elif bridge_stock > 0.0:
                bridge_interest_total += bridge_stock * par.bridge_rate
                bridge_stock = bridge_stock * (1.0 + par.bridge_rate)
                bridge_repay_t = min(bridge_stock, par.bridge_repay * GDP[t])
                bridge_stock = bridge_stock - bridge_repay_t
            bridge_peak = max(bridge_peak, bridge_stock)
        bridge_stock_path[t] = bridge_stock
        ration_budget_eff = ration_budget + bridge_draw_t - bridge_repay_t
        if par.financing_mode == 'kappa':
            # A 路/P4 兼容：tax、levy 与 κY 并列进入一般预算（κY 是额外索取权）
            base_revenue = (tax[t - 1] + levy[t - 1] + land[t]
                            + ration_budget_eff)
            general_resource = base_revenue + explicit_room
        else:
            # B/C 路：A_t 已包含资本税+股权分红+levy，替代 P4 的 tax+levy+κY
            base_revenue = (A_t_arr[t] + land[t]
                            + bridge_draw_t - bridge_repay_t)
            general_resource = base_revenue + explicit_room
        Gamma_total_arr[t] = general_resource
        general_after_repay = general_resource - h_repay

        # --- 6a. 国企 ES：生产 + 容量 + 软预算（硬化预算下内生选择）---
        es_target = min(unemployed, sCap_t)
        # 国企人均产出：市场人均产出 w_real 折价 chi_S（内生状态）
        prodS_t = (1.0 - chi_S_arr[t]) * w_real[t]
        bill_target = wS_t * es_target
        # 国企产出先自融资工资，净亏损才需外部补贴（软预算不是免费午餐）
        self_fund_cap = min(bill_target, prodS_t * es_target)
        loss_target = bill_target - self_fund_cap
        room_h = max(0.0, (par.hCap - H_rolled / GDP[t]) * GDP[t])
        soft_cap = min(loss_target, par.softRatio * bill_target, room_h)
        # 按人均口径一次性确定可雇人数，避免目标口径与实际口径不一致产生未融资缺口
        _per_worker_self = min(wS_t, prodS_t)
        _per_worker_need = wS_t - _per_worker_self
        _per_worker_soft = min(_per_worker_need, par.softRatio * wS_t)
        _G = max(0.0, general_after_repay)
        if _per_worker_need <= 1e-12:
            _es_afford = es_target
        else:
            _es1 = (_G / (_per_worker_need - _per_worker_soft)
                    if (_per_worker_need - _per_worker_soft) > 1e-12
                    else es_target)
            _es2 = (_G + room_h) / _per_worker_need
            _es_afford = min(_es1, _es2)
        ES[t] = min(es_target, _es_afford)
        # 按实际 ES 重算各融资，保证工资账单逐期闭合
        bill_es = wS_t * ES[t]
        Y_S[t] = prodS_t * ES[t]
        self_fund = min(bill_es, Y_S[t])
        loss_es = bill_es - self_fund
        soft_credit[t] = min(loss_es, soft_cap)
        es_fiscal = loss_es - soft_credit[t]
        es_fiscal_arr[t] = es_fiscal
        general_left = general_after_repay - es_fiscal
        # 效率损失（相对市场配置）与含国企的总 GDP
        eff_loss[t] = chi_S_arr[t] * w_real[t] * ES[t]
        GDP_total[t] = GDP[t] + Y_S[t]

        # ---- D2：覆盖率、软依赖、反馈/学习临界比率、僵尸持续判定 ----
        coverage[t] = (Y_S[t] / bill_es if bill_es > 0 else 0.0)
        soft_dep_t = (soft_credit[t] / bill_es if bill_es > 0 else 0.0)
        soft_dep_arr[t] = soft_dep_t
        # 开环反馈增益（未饱和区）与当期学习恢复力之比：R>1 反馈主导
        a_L_t = par.chi_learn * (0.5 + 0.5 * experience[t] / par.x_max)
        G_t = (par.chi_zom * (par.chi_max - par.chi_floor)
               * par.softRatio * w_real[t] / wS_t)
        loop_gain[t] = G_t / a_L_t if a_L_t > 0 else 0.0
        # 可判定临界①：软依赖饱和（承担比例达 softRatio 制度上限）
        soft_sat[t] = 1.0 if (par.softRatio > 0 and
                              soft_dep_t >= par.softRatio - 1e-9) else 0.0
        # 僵尸状态：软信贷制度下持续靠软信贷滚动（硬预算 softRatio=0 永不触发）
        zom_now = (coverage[t] < 1.0) and (soft_credit[t] > 0.0)
        zom_streak = zom_streak + 1 if zom_now else 0
        zombie_flag[t] = 1.0 if zom_streak >= par.zombie_persist else 0.0

        # --- 6b. 以工代赈 EW 与纯转移/社会分红通道：剩余一般预算 ---
        left_unemp = max(0.0, unemployed - ES[t])
        if par.transfer_design == 'universal':
            # A 路对照：全民社会分红（flat d=univ_rate*w，发给全体 LS，不要求工作）
            tm_n = par.LS
            tm_need = par.univ_rate * par.w * tm_n
            TM[t] = min(tm_need, max(0.0, general_left))
            tm_cov = (tm_n * (TM[t] / tm_need)) if tm_need > 0 else 0.0
            tm_recipients[t] = min(unemployed, tm_cov)
            EW[t] = 0.0
        elif ts_t > 0.0:
            # P4：剩余失业中固定比例走现金转移（按 phi[t] 替代率），其余走工赈。
            tm_n = ts_t * left_unemp
            tm_need = phi[t] * par.w * tm_n
            TM[t] = min(tm_need, max(0.0, general_left))
            tm_cov = (tm_n * (TM[t] / tm_need)) if tm_need > 0 else 0.0
            tm_recipients[t] = tm_cov
            ew_eligible = max(0.0, left_unemp - tm_cov)
            EW[t] = min(ew_eligible,
                        max(0.0, general_left - TM[t]) / wW_t)
        else:
            EW[t] = min(left_unemp, max(0.0, general_left) / wW_t)
        Urem[t] = max(0.0, left_unemp - EW[t])
        EP[t] = ES[t] + EW[t]

        # Plan A 配给账户净成本：B_net = es_fiscal + w_W·EW + TM；A_avail = κ·Y_t（GDP 基，与预算同基）；
        # Ω_t = A_avail/B_net，B_net <= 1e-12 记 +inf；桥接净提款并入可征用额度。
        B_net_arr[t] = es_fiscal + wW_t * EW[t] + TM[t]
        if par.financing_mode == 'kappa':
            A_avail_arr[t] = appr_t * GDP[t] + (bridge_draw_t - bridge_repay_t)
        else:
            A_avail_arr[t] = A_t_arr[t] + (bridge_draw_t - bridge_repay_t)
        Omega_arr[t] = (A_avail_arr[t] / B_net_arr[t]
                        if B_net_arr[t] > 1e-12 else np.inf)

        # 计划/压缩/缺口（与引擎 summary 同构）
        EP_plan = unemployed
        Eplan[t] = wW_t * EP_plan
        funded = wS_t * ES[t] + wW_t * EW[t]
        cap_share[t] = funded / Eplan[t] if Eplan[t] > 0 else 1.0
        if par.financing_mode == 'kappa':
            shortfall[t] = max(0.0, Eplan[t] - (tax[t - 1] + levy[t - 1] + land[t]))
        else:
            shortfall[t] = max(0.0, Eplan[t] - (A_t_arr[t] + land[t]))

        # --- 6c. 债务闭合 ---
        H_debt[t] = H_rolled + soft_credit[t] - h_repay
        # 可判定临界②：更新后的软债/GDP 触 hCap，僵尸融资断裂。
        # 原版本在 H_debt[t] 更新前读取，导致该诊断恒为零。
        hcap_hit[t] = 1.0 if H_debt[t] / GDP[t] >= par.hCap - 1e-9 else 0.0
        # 一般财政承担：软债偿还 + 国企净亏损补贴 + 工赈 + 现金转移
        general_spend = h_repay + es_fiscal + wW_t * EW[t] + TM[t]
        deficit[t] = max(0.0, general_spend - base_revenue)
        B_gov[t] = B_rolled + deficit[t]
        # 会计闭合：国企产出已自融资 self_fund，外部支出须由软信贷+一般预算覆盖
        unfin_gap[t] = max(0.0,
                           h_repay + es_fiscal + wW_t * EW[t] + TM[t]
                           - general_resource)

        # 人口核算断言
        assert abs(LD[t] + ES[t] + EW[t] + Urem[t] - par.LS) < 1e-8

        # ---- D3：工赈参与状态（锁定记忆）、挤出岗位、净公共就业 ----
        # wf_spell 为工赈参与强度的指数加权（归一化到 0-1），spell_decay 越大
        # 记忆越长，刻画长期参与的锁定；稳态约等于工赈就业份额。
        wf_spell[t] = (par.spell_decay * wf_spell[t - 1]
                       + (1.0 - par.spell_decay) * EW[t] / par.LS)
        crowd_out[t] = rho_S * ES[t] + rho_W * EW[t]
        net_EP[t] = EP[t] - crowd_out[t]

        # 技能（与引擎一致）：污名/锁定不通过复利折旧，统一由 Gamma 再就业
        # 概率的负向项刻画，避免乘法递推把状态压到地板。
        dep = par.delta_skill * (1.0 - par.retrain * par.retain_retrain)
        employed = (LD[t] + EP[t]) / par.LS
        unemp_share = Urem[t] / par.LS
        skill[t] = max(0.30, skill[t - 1] *
                       (employed + unemp_share * (1.0 - dep)))

        # P4：社会压力只来自未覆盖的残余失业；拿现金转移者不算“未安置”。
        # trans_share=0 时 tm_recipients 恒为 0，与 CE rev16 基线逐位一致。
        uncovered_t = max(0.0, Urem[t] - tm_recipients[t] * (1.0 - par.coverage_omit))
        stress[t] = par.alpha_s * (uncovered_t / par.LS)

        # 名义/家庭资产负债表（与引擎一致；消费含 ES/EW 工资）
        pi[t] = max(par.pi_lb, par.gamma_p * (C[t - 1] / (par.w * par.LS) - 1.0))
        P[t] = P[t - 1] * (1 + pi[t])
        i_arr[t] = max(0.0, par.rn + pi[t])
        rd[t] = i_arr[t] - pi[t]
        Yd = (w_real[t] * LD[t] + wS_t * ES[t] + wW_t * EW[t]
              + par.mu_TM * TM[t] * (1.0 - par.transfer_leakage)
              - par.mu * max(0.0, rd[t]))
        D_rolled = D[t - 1] * (1 + i_arr[t])
        desired_net = (P[t] * par.debt_share * max(0.0, par.w * par.LS - Yd)
                       - par.chi_amort *
                       max(0.0, D_rolled - par.bbar * P[t]))
        D[t] = clamp(D_rolled + desired_net, 0.0, par.b_credit * P[t])
        net_b = D[t] - D_rolled
        net_b_arr[t] = net_b
        b[t] = D[t] / P[t]
        C[t] = max(0.0, Yd + net_b / P[t])
        unfin_gap[t] = max(unfin_gap[t], 0.0)

        # ---- 第二阶段：AGI 剩余配给覆盖与通道核算 ----
        # AGI 总产出与政府可征用剩余（受 approp_rate 调配能力约束）
        AGI_surplus[t] = GDP_total[t]
        if par.financing_mode == 'kappa':
            available_ration[t] = (appr_t * (GDP[t] if par.cov_base == 'gdp' else AGI_surplus[t])
                                   + (bridge_draw_t - bridge_repay_t if par.bridge_add > 0.0 else 0.0))
        else:
            available_ration[t] = A_t_arr[t] + (bridge_draw_t - bridge_repay_t)
        cmin_t = par.q * par.w * par.LS
        # 配给通道：就业渠道（国企+工赈工资）vs 纯转移
        ration_work[t] = wS_t * ES[t] + wW_t * EW[t]
        ration_transfer[t] = TM[t]
        ration_paid = ration_work[t] + ration_transfer[t]
        work_ration_share[t] = (ration_work[t] / ration_paid
                                if ration_paid > 0 else 0.0)
        # 覆盖率（基于可征用剩余）：对生存地板、对实际发放
        cov_floor[t] = available_ration[t] / cmin_t
        cov_actual[t] = (available_ration[t] / ration_paid
                         if ration_paid > 0 else np.inf)

    # 两门/结局（与引擎同构）
    Cmin = par.q * par.w * par.LS
    ew = par.early_window
    reached = Urem[-1] < par.term_thresh
    C_below = bool(np.min(C[ew:]) < Cmin)
    C_early_below = bool(np.min(C[1:ew]) < Cmin)
    econ_crash = C_below or C_early_below
    over = stress[ew:] > par.stress_thresh
    sstreak = 0; soc_streak = 0
    for x in over:
        sstreak = sstreak + 1 if x else 0
        soc_streak = max(soc_streak, sstreak)
    social_crash = soc_streak >= par.soc_period
    early_collapse = bool(np.min(sL[1:ew]) < par.early_labor_floor)
    debt_ok = bool(np.max(B_gov / GDP) <= par.dCap + 1e-8 and
                   np.max(H_debt / GDP) <= par.hCap + 1e-8)
    # Definition 1 includes both debt ceilings in the smooth-transition gate.
    debt_crash = not debt_ok
    crash = econ_crash or social_crash or early_collapse or debt_crash
    smooth = reached and not crash
    outcome = 'smooth' if smooth else ('crash' if crash else 'not_reached')
    flags = []
    if social_crash: flags.append('social')
    if econ_crash: flags.append('econ')
    if early_collapse: flags.append('path')
    if debt_crash: flags.append('debt')

    # ---- 第二阶段标量：物质约束解除时点、配给就业依赖、phase2 可行性 ----
    cross_idx = np.argmax(cov_floor >= 1.0)
    material_crossover_t = (int(cross_idx)
                            if cov_floor[cross_idx] >= 1.0 else None)
    work_ration_share_end = float(work_ration_share[-1])
    # phase2 可行（旧毛账单口径，描述性）：实际配给全程被可征用剩余覆盖，且配给不断裂
    phase2_feasible = bool(np.min(cov_actual[1:]) >= 1.0
                           and not econ_crash)
    # 旧毛口径成功判据（保留作对照：Appendix F 与 phase2_success_gross）
    phase2_success_gross = bool(phase2_feasible and np.min(C[ew:]) >= Cmin
                                and not econ_crash and not debt_crash
                                and not social_crash)
    # Plan A 阶段二成功判据：配给账户净成本覆盖 Ω_t>=1（t>=1）、消费地板不破、
    # 无债务崩溃、无社会压力崩溃；不再要求就业复归（Urem->0）与早期就业门。
    # 旧 outcome 仍按基线复归门报告，两者并列。
    omega_min = float(np.min(Omega_arr[1:]))
    omega_min_t = int(np.argmin(Omega_arr[1:]) + 1)
    ledger_gap_max = float(np.max(unfin_gap[1:]))
    ledger_ok = bool(ledger_gap_max <= 1e-8)
    phase2_success = bool(omega_min >= 1.0 - 1e-12
                          and float(np.min(C)) >= Cmin - 1e-12
                          and not debt_crash and not social_crash
                          and ledger_ok)

    return dict(It=It, Nt=Nt, LD=LD, sL=sL, C=C, GDP=GDP, tax=tax, P=P, pi=pi,
                auto_task_share=auto_task_share, tax_capture=tax_capture,
                cap_inc=cap_inc,
                u=u, b=b, w_real=w_real, wS_path=wS_arr,
                omega=omega_arr, skill=skill,
                stress=stress, ES=ES, EW=EW, EP=EP, Urem=Urem, TM=TM,
                B_gov=B_gov, H_debt=H_debt, land=land, levy=levy, deficit=deficit,
                soft_credit=soft_credit, unfin_gap=unfin_gap,
                es_fiscal_arr=es_fiscal_arr, B_net_arr=B_net_arr,
                A_avail_arr=A_avail_arr, Omega_arr=Omega_arr,
                Y_S=Y_S, eff_loss=eff_loss, GDP_total=GDP_total,
                chi_S=chi_S_arr, experience=experience, loop_gain=loop_gain,
                coverage=coverage, soft_dep=soft_dep_arr,
                zombie_flag=zombie_flag, soft_sat=soft_sat, hcap_hit=hcap_hit,
                AGI_surplus=AGI_surplus,
                available_ration=available_ration,
                cov_floor=cov_floor,
                cov_actual=cov_actual, ration_work=ration_work,
                ration_transfer=ration_transfer,
                work_ration_share=work_ration_share,
                tm_recipients=tm_recipients,
                crowd_out=crowd_out, wf_spell=wf_spell, net_EP=net_EP,
                Eplan=Eplan, shortfall=shortfall, cap_share=cap_share,
                outcome=outcome, crash_type='+'.join(flags) if flags else 'none',
                reached=bool(reached), minC=float(np.min(C)), Cmin=float(Cmin),
                omega_min=omega_min, omega_min_t=omega_min_t,
                deficit_max=float(np.max(deficit[1:])),
                unfin_gap_max=float(np.max(unfin_gap[1:])),
                sL_end=float(sL[-1]), EP_end=float(EP[-1]),
                Urem_end=float(Urem[-1]),
                debt_ratio_end=float(B_gov[-1] / GDP[-1]),
                h_debt_ratio_end=float(H_debt[-1] / GDP[-1]),
                h_debt_ratio_max=float(np.max(H_debt / GDP)),
                debt_ratio_max=float(np.max(B_gov / GDP)),
                debt_ceiling_respected=debt_ok,
                h_debt_end=float(H_debt[-1]),
                Y_S_end=float(Y_S[-1]),
                eff_loss_end=float(eff_loss[-1]),
                eff_loss_peak=float(np.max(eff_loss[1:])),
                chi_S_end=float(chi_S_arr[-1]),
                chi_S_min=float(np.min(chi_S_arr[1:])),
                chi_S_max=float(np.max(chi_S_arr[1:])),
                # D1/D2 深化标量
                experience_end=float(experience[-1]),
                coverage_end=float(coverage[-1]),
                coverage_min=float(np.min(coverage[1:])),
                loop_gain_end=float(loop_gain[-1]),
                loop_gain_max=float(np.max(loop_gain[1:])),
                soft_dep_end=float(soft_dep_arr[-1]),
                soft_sat_first=(int(np.argmax(soft_sat >= 1.0))
                                if np.any(soft_sat >= 1.0) else None),
                hcap_hit_first=(int(np.argmax(hcap_hit >= 1.0))
                                if np.any(hcap_hit >= 1.0) else None),
                hcap_hit_end=bool(hcap_hit[-1] > 0),
                zombie_periods=int(np.sum(zombie_flag[1:])),
                zombie_end=bool(zombie_flag[-1] > 0),
                zombie_first=(int(np.argmax(zombie_flag >= 1.0))
                              if np.any(zombie_flag >= 1.0) else None),
                gdp_total_end=float(GDP_total[-1]),
                state_share_gdp=float(Y_S[-1] / GDP_total[-1]),
                social_crash=bool(social_crash), econ_crash=bool(econ_crash),
                early_collapse=bool(early_collapse), debt_crash=bool(debt_crash),
                stress_peak=float(np.max(stress)),
                material_crossover_t=material_crossover_t,
                work_ration_share_end=work_ration_share_end,
                tm_recipients_end=float(tm_recipients[-1]),
                trans_share=float(trans_share_eff_arr[-1]),
                phase2_feasible=phase2_feasible, phase2_success=phase2_success,
                ledger_gap_max=ledger_gap_max, ledger_ok=ledger_ok,
                financing_mode=str(par.financing_mode),
                tau_K=float(tau_eff_arr[-1]), theta=float(theta_eff_arr[-1]),
                theta_requested=float(par.theta), theta_max=float(par.theta_max),
                eta_theta=float(par.eta_theta), gov_loss=float(par.gov_loss),
                flight_tau=float(par.flight_tau), flight_theta=float(par.flight_theta),
                A_t_arr=A_t_arr, Gamma_total_arr=Gamma_total_arr,
                tax_cap_arr=tax_cap_arr, equity_div_arr=equity_div_arr,
                tau_eff_arr=tau_eff_arr, theta_eff_arr=theta_eff_arr,
                sCap_eff_arr=sCap_eff_arr, trans_share_eff_arr=trans_share_eff_arr,
                phase2_success_gross=phase2_success_gross,
                bridge_stock_end=float(bridge_stock), bridge_peak=float(bridge_peak),
                bridge_stock_path=bridge_stock_path, bridge_interest_total=float(bridge_interest_total),
                stress_end=float(stress[-1]),
                stress_peak_uncovered=float(np.max(stress[1:])),
                cov_floor_min=float(np.min(cov_floor[1:])),
                cov_actual_min=float(np.min(cov_actual[1:])),
                # D3 标量：末期挤出、净就业、工赈参与峰值、末期技能
                crowd_out_end=float(crowd_out[-1]),
                net_EP_end=float(net_EP[-1]),
                wf_spell_peak=float(np.max(wf_spell[1:])),
                net_employment_ratio=float(net_EP[-1] / EP[-1]) if EP[-1] > 0 else 1.0,
                skill_end=float(skill[-1]))


def simulate_china_ondemand(par, max_iter=8, tol=1e-10):
    """Bridge drawn only against the coverage gap (no unconditional full draw).

    Plan A gap: gap_t = max(0, B_net_t - A_avail_t), i.e. the shortfall of the
    net-cost ration-account bill over the claim (GDP base) in a no-bridge run.
    The schedule is iterated until Omega_t >= 1 is restored or the per-period
    cap binds.
    """
    import copy as _copy
    p0 = _copy.copy(par); p0.bridge_ondemand = False; p0.bridge_add = 0.0
    r0 = simulate_china(p0)
    gap = np.maximum(0.0, r0['B_net_arr'] - r0['A_avail_arr'])
    draws = np.minimum(par.bridge_add * r0['GDP'], gap)
    r = r0
    for _ in range(max_iter):
        p = _copy.copy(par); p.bridge_ondemand = True; p.bridge_gap_vec = draws
        r = simulate_china(p)
        resid = np.maximum(0.0, r['B_net_arr'] - r['A_avail_arr'])
        if resid.max() < tol:
            break
        cap = par.bridge_add * r['GDP']
        cap[par.bridge_window:] = 0.0
        draws = np.minimum(cap, draws + resid)
    else:
        p = _copy.copy(par); p.bridge_ondemand = True; p.bridge_gap_vec = draws
        r = simulate_china(p)
    return r


# ---- 权威基准（直接调用引擎）----
def baseline_case(regime):
    if regime == 'none':
        p = unified.Params(tau=0.05, phi_max=0.15, wP_mode='fixed',
                           wage_slack='market', pe_policy='fixed', pE=0.0)
    elif regime == 'transfer':
        p = unified.Params(tau=0.15, phi_max=0.65, wP_mode='fixed',
                           wage_slack='market', pe_policy='fixed', pE=0.0)
    else:  # workfare full absorption（权威 check 配置）
        p = unified.Params(tau=0.15, eta=0.40, mu_TM=0.50, phi_max=0.02,
                           pe_policy='full_absorption', wP_mode='fixed',
                           wage_slack='market')
    return p, unified.simulate_unified(p)


def line_baseline(regime, r):
    return (f'{regime:>9} : outcome={r["outcome"]:>10} minC={np.min(r["C"]):.3f} '
            f'EP_end={r["EP"][-1]:.3f} Urem={r["Urem"][-1]:.3f} [engine]')


def line_china(r):
    return (f'{"china":>9} : outcome={r["outcome"]:>10} minC={r["minC"]:.3f} '
            f'EP_end={r["EP_end"]:.3f} (ES={r["ES"][-1]:.3f} EW={r["EW"][-1]:.3f}) '
            f'Urem={r["Urem_end"]:.3f} debtR={r["debt_ratio_end"]:.3f} '
            f'Hdebt={r["h_debt_end"]:.3f} crash={r["crash_type"]}\n'
            f'{"":>9}   Y_S={r["Y_S_end"]:.3f} (占GDP {r["state_share_gdp"]*100:.1f}%) '
            f'effLoss_end={r["eff_loss_end"]:.3f} peak={r["eff_loss_peak"]:.3f}\n'
            f'{"":>9}   chi_S: end={r["chi_S_end"]:.3f} '
            f'min={r["chi_S_min"]:.3f} max={r["chi_S_max"]:.3f}\n'
            f'{"":>9}   phase2: feasible={r["phase2_feasible"]} '
            f'material_crossover=t{r["material_crossover_t"]} '
            f'work_ration_share={r["work_ration_share_end"]:.3f}')


def test_parity():
    """退化中国参数，应等于引擎 full-absorption（fixed 口径）。"""
    p = ChinaParams(tau=0.15, eta=0.40, mu_TM=0.50, phi_max=0.02,
                    wP_mode='fixed', wage_slack='market',
                    sCap=0.0, softRatio=0.0, land0=0.0,
                    dCap=0.0, B_gov0=0.0,
                    trans_share=0.0, ration_finance=False,
                    financing_mode='kappa')
    rc = simulate_china(p)
    pe, re = baseline_case('workfare')
    keys = ['sL', 'C', 'LD', 'EP', 'Urem', 'omega', 'skill', 'stress']
    worst = 0.0
    for k in keys:
        a = rc[k]
        b = re[k]
        d = float(np.max(np.abs(a - b)))
        worst = max(worst, d)
    ok = worst < 1e-8
    print('parity vs engine full-absorption: max|diff|=%.2e -> %s'
          % (worst, 'PASS' if ok else 'FAIL'))
    return ok


if __name__ == '__main__':
    print('中国版宏观接管模型 —— 包装引擎，四制度对照')
    print('=' * 95)
    parity_ok = test_parity()
    print('-' * 95)
    for regime in ['none', 'transfer', 'workfare']:
        _, r = baseline_case(regime)
        print(line_baseline(regime, r))
    cp = ChinaParams(tau=0.15, chi_endog=False)
    rc = simulate_china(cp)
    print(line_china(rc))
    # NOTE: the 'workfare' line above is the engine's balanced-budget closure
    # (current tax only: no borrowing, no land revenue), i.e. ZERO fiscal space.
    # It is not compared at the same fiscal setting as the 'china' line.
    # The same-setting comparison is workfare alone under the China fiscal gate:
    rw = simulate_china(ChinaParams(tau=0.15, chi_endog=False, sCap=0.0))
    print('%9s : outcome=%10s minC=%.3f (workfare alone, SAME fiscal gate as china)'
          % ('workfare*', rw['outcome'], rw['minC']))
    print('fiscal closure max unfin = %.2e' % np.max(rc['unfin_gap'][1:]))
    assert parity_ok, 'parity failed'
    assert np.max(rc['unfin_gap'][1:]) < 1e-8, 'fiscal closure broken'
    assert rc['debt_ceiling_respected'], 'debt ceiling violated'
    print('\nDONE')

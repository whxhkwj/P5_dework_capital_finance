# -*- coding: utf-8 -*-
"""
P5 main Agent 1 — A/B/C 三路第一轮全网格定义与单点运行器。
只读共享规范: P5_model_spec.md / P5_research_protocol.md / shared/p5_core_grids.md。
本脚本不修改共享引擎、不读取其他 main/con Agent 输出。
"""
import os
import sys
import math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE_DIR = os.path.normpath(os.path.join(HERE, '..', 'engine'))
if ENGINE_DIR not in sys.path:
    sys.path.insert(0, ENGINE_DIR)
import china_macro_model_p5 as M  # noqa: E402

# ---------------------------------------------------------------------------
# 核心网格（与 shared/p5_core_grids.md 逐字对齐）
# ---------------------------------------------------------------------------
gA_core = [0.10, 0.145, 0.30, 0.60, 1.00, 1.50]
mu_core = [0.30, 0.50, 0.80]
phi_max_core = [0.50, 0.65, 0.80]
tau_core = [0.0, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 1.0]
theta_core = [0.0, 0.15, 0.30, 0.50, 0.75, 1.0]
kappa_core = [0.0, 0.25, 0.50, 0.75, 1.0]
univ_core = [0.20, 0.30, 0.40]

# 固定 P5 基准（shared/p5_core_grids.md 第 5 行：chi_endog=False, sCap=0,
# trans_share=1, ration_finance=True, T=80；其余沿用引擎默认）
BASE_KW = dict(
    chi_endog=False,
    sCap=0.0,
    trans_share=1.0,
    ration_finance=True,
    T=80,
)

CSV_COLUMNS = [
    'agent', 'route', 'financing_mode', 'gA', 'tau_K', 'theta', 'theta_eff',
    'kappa', 'mu_TM', 'phi_max', 'phi_base', 'resp', 'transfer_design',
    'univ_rate', 'transfer_leakage', 'coverage_omit', 'flight_tau',
    'flight_theta', 'tax_capture_erosion', 'eta', 'eta_theta', 'theta_max',
    'gov_loss', 'dCap', 'B_gov0', 'land0', 'transition_years',
    'phase2_success', 'Omega_min', 'minC', 'binding_gate', 'debt_crash',
    'social_crash', 'ledger_gap_max', 'A_end_over_GDP', 'B_end_over_GDP',
    # 诊断/审计附加列
    'outcome', 'crash_type', 'debt_ratio_max', 'h_debt_ratio_max',
    'debt_ratio_end', 'h_debt_ratio_end', 'tax_cap_end_over_GDP',
    'equity_div_end_over_GDP', 'levy_end_over_GDP', 'Omega_min_t',
    'ledger_ok', 'error',
]


def _finite(x):
    return x is not None and isinstance(x, (int, float)) and math.isfinite(x)


def binding_gate(r):
    """按 shared/p5_core_grids.md 的 binding_gate 优先级判定。"""
    if r['omega_min'] < 1.0 - 1e-12:
        return 'omega'
    if r['minC'] < r['Cmin'] - 1e-12:
        return 'econ'
    if r['debt_crash']:
        return 'debt'
    if r['social_crash']:
        return 'social'
    if r['ledger_gap_max'] > 1e-8:
        return 'ledger'
    return 'none'


def run_one(route, gA, financing_mode, tau_K=0.15, theta=0.0, kappa=0.5,
            mu_TM=0.50, phi_max=0.65, transfer_design='existing',
            univ_rate=0.30, phi_base=0.15, resp=0.50,
            transfer_leakage=0.0, coverage_omit=0.0, flight_tau=0.0,
            flight_theta=0.0, tax_capture_erosion=0.0, eta=0.40,
            eta_theta=0.0, theta_max=1.0, gov_loss=0.0, dCap=0.73,
            B_gov0=0.685, land0=0.036, transition_years=0, extra=None):
    """运行单点实验，返回与 CSV_COLUMNS 对齐的行字典。任何异常都被保留为失败点。"""
    kw = dict(BASE_KW)
    kw.update(dict(
        financing_mode=financing_mode, gA=gA, tau_K=float(tau_K),
        theta=float(theta), approp_rate=float(kappa), mu_TM=float(mu_TM),
        phi_max=float(phi_max), phi_base=float(phi_base), resp=float(resp),
        transfer_design=transfer_design, univ_rate=float(univ_rate),
        transfer_leakage=float(transfer_leakage),
        coverage_omit=float(coverage_omit), flight_tau=float(flight_tau),
        flight_theta=float(flight_theta),
        tax_capture_erosion=float(tax_capture_erosion), eta=float(eta),
        eta_theta=float(eta_theta), theta_max=float(theta_max),
        gov_loss=float(gov_loss), dCap=float(dCap), B_gov0=float(B_gov0),
        land0=float(land0),
    ))
    if extra:
        kw.update(extra)

    row = {c: '' for c in CSV_COLUMNS}
    row.update(dict(
        agent='main_1', route=route, financing_mode=financing_mode, gA=gA,
        tau_K=tau_K, theta=theta, kappa=kappa, mu_TM=mu_TM,
        phi_max=phi_max, phi_base=phi_base, resp=resp,
        transfer_design=transfer_design, univ_rate=univ_rate,
        transfer_leakage=transfer_leakage, coverage_omit=coverage_omit,
        flight_tau=flight_tau, flight_theta=flight_theta,
        tax_capture_erosion=tax_capture_erosion, eta=eta, eta_theta=eta_theta,
        theta_max=theta_max, gov_loss=gov_loss, dCap=dCap, B_gov0=B_gov0,
        land0=land0, transition_years=transition_years,
    ))

    try:
        par = M.ChinaParams(**kw)
        r = M.simulate_china(par)

        A_end = float(r['A_t_arr'][-1])
        GDP_end = float(r['GDP'][-1])
        B_end = float(r['B_gov'][-1])
        tax_cap_end = float(r['tax_cap_arr'][-1])
        eq_div_end = float(r['equity_div_arr'][-1])
        levy_end = float(r['levy'][-1])

        metrics = dict(
            omega_min=float(r['omega_min']), minC=float(r['minC']),
            Cmin=float(r['Cmin']), debt_crash=bool(r['debt_crash']),
            social_crash=bool(r['social_crash']),
            ledger_gap_max=float(r['ledger_gap_max']),
            ledger_ok=bool(r['ledger_ok']),
            phase2_success=bool(r['phase2_success']),
            outcome=str(r['outcome']), crash_type=str(r['crash_type']),
            debt_ratio_max=float(r['debt_ratio_max']),
            h_debt_ratio_max=float(r['h_debt_ratio_max']),
            debt_ratio_end=float(r['debt_ratio_end']),
            h_debt_ratio_end=float(r['h_debt_ratio_end']),
            tax_cap_end=tax_cap_end, eq_div_end=eq_div_end, levy_end=levy_end,
            A_end=A_end, GDP_end=GDP_end, B_end=B_end,
            Omega_min_t=int(r['omega_min_t']),
            theta_eff=float(r['theta']),
        )
        # 非有限值视为崩溃
        for key in ('omega_min', 'minC', 'A_end', 'B_end'):
            if not _finite(metrics[key]):
                raise RuntimeError('non-finite metric: %s' % key)

        gate = binding_gate(metrics)
        row.update(dict(
            phase2_success=metrics['phase2_success'],
            Omega_min=metrics['omega_min'], minC=metrics['minC'],
            binding_gate=gate, debt_crash=metrics['debt_crash'],
            social_crash=metrics['social_crash'],
            ledger_gap_max=metrics['ledger_gap_max'],
            A_end_over_GDP=metrics['A_end'] / metrics['GDP_end'],
            B_end_over_GDP=metrics['B_end'] / metrics['GDP_end'],
            outcome=metrics['outcome'], crash_type=metrics['crash_type'],
            debt_ratio_max=metrics['debt_ratio_max'],
            h_debt_ratio_max=metrics['h_debt_ratio_max'],
            debt_ratio_end=metrics['debt_ratio_end'],
            h_debt_ratio_end=metrics['h_debt_ratio_end'],
            tax_cap_end_over_GDP=metrics['tax_cap_end'] / metrics['GDP_end'],
            equity_div_end_over_GDP=metrics['eq_div_end'] / metrics['GDP_end'],
            levy_end_over_GDP=metrics['levy_end'] / metrics['GDP_end'],
            Omega_min_t=metrics['Omega_min_t'],
            ledger_ok=metrics['ledger_ok'], theta_eff=metrics['theta_eff'],
            error='',
        ))
    except Exception as exc:  # 失败即结果：保留崩溃点
        row.update(dict(
            phase2_success=False, Omega_min=math.nan, minC=math.nan,
            binding_gate='crash', debt_crash=True, social_crash=False,
            ledger_gap_max=math.nan, A_end_over_GDP=math.nan,
            B_end_over_GDP=math.nan, outcome='crash',
            crash_type=type(exc).__name__, error=str(exc),
            ledger_ok=False,
        ))
    return row


# ---------------------------------------------------------------------------
# 网格展开
# ---------------------------------------------------------------------------

def _iter_A():
    # existing: gA × kappa × mu × phi_max
    for gA in gA_core:
        for kappa in kappa_core:
            for mu in mu_core:
                for phi_max in phi_max_core:
                    yield dict(
                        route='A', gA=gA, financing_mode='kappa',
                        tau_K=0.15, theta=0.0, kappa=kappa, mu_TM=mu,
                        phi_max=phi_max, transfer_design='existing',
                        univ_rate=0.30,
                    )
    # universal: gA × kappa × mu × univ_rate（phi_max 固定 0.65，记录在案）
    for gA in gA_core:
        for kappa in kappa_core:
            for mu in mu_core:
                for ur in univ_core:
                    yield dict(
                        route='A', gA=gA, financing_mode='kappa',
                        tau_K=0.15, theta=0.0, kappa=kappa, mu_TM=mu,
                        phi_max=0.65, transfer_design='universal',
                        univ_rate=ur,
                    )


def _iter_B():
    # existing: gA × tau × mu × phi_max
    for gA in gA_core:
        for tau in tau_core:
            for mu in mu_core:
                for phi_max in phi_max_core:
                    yield dict(
                        route='B', gA=gA, financing_mode='tax',
                        tau_K=tau, theta=0.0, kappa=0.0, mu_TM=mu,
                        phi_max=phi_max, transfer_design='existing',
                        univ_rate=0.30,
                    )
    # universal subset: gA × tau × mu, univ_rate=0.30
    gA_Bu = [0.10, 0.30, 0.60, 1.00]
    tau_Bu = [0.0, 0.25, 0.50, 0.75, 1.0]
    for gA in gA_Bu:
        for tau in tau_Bu:
            for mu in mu_core:
                yield dict(
                    route='B', gA=gA, financing_mode='tax',
                    tau_K=tau, theta=0.0, kappa=0.0, mu_TM=mu,
                    phi_max=0.65, transfer_design='universal',
                    univ_rate=0.30,
                )


def _iter_C():
    gA_C = [0.145, 0.30, 0.60, 1.00, 1.50]
    # existing: gA × tau × theta × mu, phi_max=0.65
    for gA in gA_C:
        for tau in tau_core:
            for theta in theta_core:
                for mu in mu_core:
                    yield dict(
                        route='C', gA=gA, financing_mode='equity',
                        tau_K=tau, theta=theta, kappa=0.0, mu_TM=mu,
                        phi_max=0.65, transfer_design='existing',
                        univ_rate=0.30,
                    )
    # universal subset: gA × tau × theta × mu, univ_rate=0.30
    gA_Cu = [0.30, 0.60, 1.00]
    tau_Cu = [0.15, 0.30, 0.50, 1.0]
    theta_Cu = [0.15, 0.50, 1.0]
    for gA in gA_Cu:
        for tau in tau_Cu:
            for theta in theta_Cu:
                for mu in mu_core:
                    yield dict(
                        route='C', gA=gA, financing_mode='equity',
                        tau_K=tau, theta=theta, kappa=0.0, mu_TM=mu,
                        phi_max=0.65, transfer_design='universal',
                        univ_rate=0.30,
                    )
    # 强制角点（shared 要求）：(1,1),(1,0),(0,1),(0.15,1)；已在网格内者重复标注无妨
    for gA in [0.30, 1.00]:
        for tau, theta in [(1.0, 1.0), (1.0, 0.0), (0.0, 1.0), (0.15, 1.0)]:
            yield dict(
                route='C', gA=gA, financing_mode='equity',
                tau_K=tau, theta=theta, kappa=0.0, mu_TM=0.50,
                phi_max=0.65, transfer_design='existing', univ_rate=0.30,
            )


def grid_rows():
    for kw in _iter_A():
        yield run_one(**kw)
    for kw in _iter_B():
        yield run_one(**kw)
    for kw in _iter_C():
        yield run_one(**kw)


if __name__ == '__main__':
    n = 0
    for row in grid_rows():
        n += 1
    print('total rows:', n)

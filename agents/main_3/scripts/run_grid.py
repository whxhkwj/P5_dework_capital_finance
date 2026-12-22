# -*- coding: utf-8 -*-
"""
P5 main_3 — A/B/C 第一轮全网格实验脚本（独立复跑）。
只读共享规范：P5_model_spec.md / P5_research_protocol.md / shared/p5_core_grids.md。
本脚本不读取其他 main/con Agent 的任何输出。

输出：outputs/A_grid.csv, outputs/B_grid.csv, outputs/C_grid.csv
所有失败/不可行/崩溃/非单调点一律保留，不剔除。
"""
import os
import sys
import json
import math
import time
import traceback
import numpy as np
import csv

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)                      # agents/main_3/
ENGINE_DIR = os.path.join(BASE, 'engine')
OUT_DIR = os.path.join(BASE, 'outputs')
LOG_DIR = os.path.join(BASE, 'logs')
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

sys.path.insert(0, ENGINE_DIR)
import china_macro_model_p5 as m  # noqa: E402

# ----------------------------------------------------------------------------
# 核心网格（shared/p5_core_grids.md，不得删减）
# ----------------------------------------------------------------------------
gA_core = [0.10, 0.145, 0.30, 0.60, 1.00, 1.50]
mu_core = [0.30, 0.50, 0.80]
phi_max_core = [0.50, 0.65, 0.80]
tau_core = [0.0, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 1.0]
theta_core = [0.0, 0.15, 0.30, 0.50, 0.75, 1.0]
kappa_grid = [0.0, 0.25, 0.50, 0.75, 1.0]
univ_rates = [0.2, 0.3, 0.4]

# P5 主基准固定设定（spec §1, §5）
FIXED = dict(
    chi_endog=False,
    sCap=0.0,
    trans_share=1.0,
    ration_finance=True,
    T=80,
    eta=0.40,
    eta_theta=0.0,
    gov_loss=0.0,
    flight_tau=0.0,
    flight_theta=0.0,
    tax_capture_erosion=0.0,
    tax_replacement=0.0,
    transfer_leakage=0.0,
    coverage_omit=0.0,
    theta_max=1.0,
    dCap=0.73,
    B_gov0=0.685,
    land0=0.036,
    ai_levy=0.0,
)

CSV_COLUMNS = [
    'agent', 'route', 'financing_mode', 'gA', 'tau_K', 'theta', 'theta_eff',
    'kappa', 'mu_TM', 'phi_max', 'phi_base', 'resp', 'transfer_design',
    'univ_rate', 'transfer_leakage', 'coverage_omit', 'flight_tau',
    'flight_theta', 'tax_capture_erosion', 'eta', 'eta_theta', 'theta_max',
    'gov_loss', 'dCap', 'B_gov0', 'land0', 'transition_years',
    'phase2_success', 'Omega_min', 'minC', 'binding_gate', 'debt_crash',
    'social_crash', 'ledger_gap_max', 'A_end_over_GDP', 'B_end_over_GDP',
    # 额外诊断列（规范要求列之外，便于审计）
    'error', 'outcome', 'econ_crash', 'ledger_ok', 'debt_ratio_max',
    'h_debt_ratio_max', 'stress_peak', 'Urem_end', 'Cmin',
]


def _clean(x):
    """非有限值标准化：保留 inf 字符串，nan 记 NA。"""
    if x is None:
        return 'NA'
    if isinstance(x, (int, float, np.floating)):
        v = float(x)
        if math.isnan(v):
            return 'NA'
        if math.isinf(v):
            return 'inf' if v > 0 else '-inf'
        return v
    return x


def build_grid(route):
    """按 shared/p5_core_grids.md 生成 (route, design, kwargs) 列表。"""
    rows = []
    if route == 'A':
        # existing: gA x kappa x mu x phi_max；financing_mode='kappa', tau=0.15
        for gA in gA_core:
            for kappa in kappa_grid:
                for mu in mu_core:
                    for phi_max in phi_max_core:
                        kw = dict(FIXED)
                        kw.update(financing_mode='kappa', tau_K=0.15, theta=0.0,
                                  approp_rate=kappa, kappa=kappa, gA=gA,
                                  mu_TM=mu, phi_max=phi_max,
                                  transfer_design='existing')
                        rows.append(('existing', kw))
        # universal: gA x kappa x mu x univ_rate；phi_max 固定 0.65
        for gA in gA_core:
            for kappa in kappa_grid:
                for mu in mu_core:
                    for ur in univ_rates:
                        kw = dict(FIXED)
                        kw.update(financing_mode='kappa', tau_K=0.15, theta=0.0,
                                  approp_rate=kappa, kappa=kappa, gA=gA,
                                  mu_TM=mu, phi_max=0.65,
                                  transfer_design='universal', univ_rate=ur)
                        rows.append(('universal', kw))
    elif route == 'B':
        # existing: gA x tau x mu x phi_max；financing_mode='tax', theta=0
        for gA in gA_core:
            for tau in tau_core:
                for mu in mu_core:
                    for phi_max in phi_max_core:
                        kw = dict(FIXED)
                        kw.update(financing_mode='tax', tau_K=tau, theta=0.0,
                                  gA=gA, mu_TM=mu, phi_max=phi_max,
                                  transfer_design='existing')
                        rows.append(('existing', kw))
        # universal subset
        for gA in [0.10, 0.30, 0.60, 1.00]:
            for tau in [0.0, 0.25, 0.50, 0.75, 1.0]:
                for mu in mu_core:
                    kw = dict(FIXED)
                    kw.update(financing_mode='tax', tau_K=tau, theta=0.0,
                              gA=gA, mu_TM=mu, phi_max=0.65,
                              transfer_design='universal', univ_rate=0.30)
                    rows.append(('universal', kw))
    elif route == 'C':
        # existing: gA subset x tau x theta x mu；phi_max=0.65
        for gA in [0.145, 0.30, 0.60, 1.00, 1.50]:
            for tau in tau_core:
                for theta in theta_core:
                    for mu in mu_core:
                        kw = dict(FIXED)
                        kw.update(financing_mode='equity', tau_K=tau, theta=theta,
                                  gA=gA, mu_TM=mu, phi_max=0.65,
                                  transfer_design='existing')
                        rows.append(('existing', kw))
        # universal subset
        for gA in [0.30, 0.60, 1.00]:
            for tau in [0.15, 0.30, 0.50, 1.0]:
                for theta in [0.15, 0.50, 1.0]:
                    for mu in mu_core:
                        kw = dict(FIXED)
                        kw.update(financing_mode='equity', tau_K=tau, theta=theta,
                                  gA=gA, mu_TM=mu, phi_max=0.65,
                                  transfer_design='universal', univ_rate=0.30)
                        rows.append(('universal', kw))
    else:
        raise ValueError(route)
    return rows


def binding_gate(omega_min, minC, cmin, debt_crash, social_crash, ledger_gap):
    if not math.isfinite(omega_min) or omega_min < 1.0:
        return 'omega'
    if not math.isfinite(minC) or minC < cmin:
        return 'econ'
    if debt_crash:
        return 'debt'
    if social_crash:
        return 'social'
    if ledger_gap > 1e-8:
        return 'ledger'
    return 'none'


def run_one(route, design, kw):
    """单次实验；任何异常都捕获并记为失败点，不抛出中断网格。"""
    rec = {c: '' for c in CSV_COLUMNS}
    rec.update(dict(
        agent='main_3', route=route, financing_mode=kw['financing_mode'],
        gA=kw['gA'], tau_K=kw['tau_K'], theta=kw['theta'],
        kappa=kw.get('approp_rate', 0.0), mu_TM=kw['mu_TM'],
        phi_max=kw['phi_max'], phi_base=0.15, resp=0.50,
        transfer_design=design, univ_rate=kw.get('univ_rate', 0.30),
        transfer_leakage=kw['transfer_leakage'],
        coverage_omit=kw['coverage_omit'], flight_tau=kw['flight_tau'],
        flight_theta=kw['flight_theta'],
        tax_capture_erosion=kw['tax_capture_erosion'], eta=kw['eta'],
        eta_theta=kw['eta_theta'], theta_max=kw['theta_max'],
        gov_loss=kw['gov_loss'], dCap=kw['dCap'], B_gov0=kw['B_gov0'],
        land0=kw['land0'], transition_years=0,
    ))
    try:
        par = m.ChinaParams(**kw)
        r = m.simulate_china(par)
        omega_min = float(r['omega_min'])
        minC = float(r['minC'])
        cmin = float(r['Cmin'])
        debt_crash = bool(r['debt_crash'])
        social_crash = bool(r['social_crash'])
        ledger_gap = float(r['ledger_gap_max'])
        ledger_ok = bool(r['ledger_ok'])
        gdp_end = float(r['GDP'][-1])
        A_end = float(r['A_t_arr'][-1])
        A_over_gdp = (A_end / gdp_end) if gdp_end > 1e-12 else float('nan')
        B_over_gdp = float(r['debt_ratio_end'])
        gate = binding_gate(omega_min, minC, cmin, debt_crash, social_crash,
                            ledger_gap)
        rec.update(dict(
            phase2_success=bool(r['phase2_success']),
            Omega_min=_clean(omega_min), minC=_clean(minC),
            binding_gate=gate, debt_crash=debt_crash,
            social_crash=social_crash, ledger_gap_max=_clean(ledger_gap),
            A_end_over_GDP=_clean(A_over_gdp), B_end_over_GDP=_clean(B_over_gdp),
            error='', outcome=r['outcome'], econ_crash=bool(r['econ_crash']),
            ledger_ok=ledger_ok, debt_ratio_max=float(r['debt_ratio_max']),
            h_debt_ratio_max=float(r['h_debt_ratio_max']),
            stress_peak=float(r['stress_peak']), Urem_end=float(r['Urem_end']),
            Cmin=cmin, theta_eff=float(r['theta']),
        ))
        # 账本硬条件记录（spec §8）
        if not ledger_ok:
            rec['error'] = 'ledger_gap>1e-8'
    except Exception as e:  # 崩溃点保留为结果
        rec.update(dict(
            phase2_success=False, Omega_min='NA', minC='NA',
            binding_gate='crash', debt_crash=True, social_crash=False,
            ledger_gap_max='NA', A_end_over_GDP='NA', B_end_over_GDP='NA',
            error=f'{type(e).__name__}: {e}', outcome='exception',
            econ_crash=True, ledger_ok=False, debt_ratio_max='NA',
            h_debt_ratio_max='NA', stress_peak='NA', Urem_end='NA',
            Cmin='NA', theta_eff='NA',
        ))
    return rec


def write_csv(route, records):
    path = os.path.join(OUT_DIR, f'{route}_grid.csv')
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        w.writeheader()
        for rec in records:
            w.writerow(rec)
    return path


def main():
    t0 = time.time()
    log_path = os.path.join(LOG_DIR, 'run.log')
    logf = open(log_path, 'w', encoding='utf-8')

    def log(msg):
        line = f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] {msg}'
        print(line)
        logf.write(line + '\n')
        logf.flush()

    log('P5 main_3 A/B/C first-round full grid start')
    log(f'engine dir: {ENGINE_DIR}')

    all_records = {'A': [], 'B': [], 'C': []}
    counts = {}
    for route in ['A', 'B', 'C']:
        rows = build_grid(route)
        counts[route] = len(rows)
        log(f'route {route}: {len(rows)} parameter combinations')
        for i, (design, kw) in enumerate(rows):
            rec = run_one(route, design, kw)
            all_records[route].append(rec)
            if (i + 1) % 100 == 0:
                log(f'  {route} progress {i+1}/{len(rows)}')
        write_csv(route, all_records[route])
        n_pass = sum(1 for r in all_records[route] if r['phase2_success'] is True)
        log(f'route {route} done: total={len(all_records[route])} pass={n_pass} '
            f'fail={len(all_records[route])-n_pass}')

    # 汇总：失败/不可行点
    fail_rows = []
    for route, recs in all_records.items():
        for r in recs:
            if r['phase2_success'] is not True:
                fail_rows.append(r)
    fail_path = os.path.join(OUT_DIR, 'failure_summary.csv')
    with open(fail_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        w.writeheader()
        for r in fail_rows:
            w.writerow(r)

    elapsed = time.time() - t0
    log(f'failure_summary: {len(fail_rows)} rows -> {fail_path}')
    log(f'grid run finished in {elapsed:.1f}s; counts={counts}')
    logf.close()
    return all_records


if __name__ == '__main__':
    main()

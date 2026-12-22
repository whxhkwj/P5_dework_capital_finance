# -*- coding: utf-8 -*-
"""
P5 约束 Agent：消费地板 / 配给交付约束扫描（con_delivery）
=========================================================
在 A(kappa) / B(tax) / C(equity) 三路分别叠加：
  mu_TM, phi_max, resp, transfer_design(existing/universal), univ_rate,
  transfer_leakage, coverage_omit
先单因子，再关键组合（baseline / repair / leakage / universal）。
全部失败、破裂、非单调点保留在 outputs/constraint_grid.csv。

只读规范：P5_model_spec.md / P5_research_protocol.md / shared/p5_core_grids.md
引擎副本：engine/china_macro_model_p5.py（P5 基准 sCap=0, trans_share=1,
ration_finance=True, T=80, chi_endog=False）。
"""
import os
import sys
import json
import time
import itertools
import logging
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
AGENT = os.path.dirname(HERE)
ENG = os.path.join(AGENT, 'engine')
sys.path.insert(0, ENG)

from china_macro_model_p5 import ChinaParams, simulate_china  # noqa: E402

OUT = os.path.join(AGENT, 'outputs')
FIG = os.path.join(AGENT, 'figs')
LOG = os.path.join(AGENT, 'logs')
for d in (OUT, FIG, LOG):
    os.makedirs(d, exist_ok=True)

# ----------------------------------------------------------------------------
# 日志
log_path = os.path.join(LOG, 'run.log')
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s [%(levelname)s] %(message)s',
                    handlers=[logging.FileHandler(log_path, mode='w', encoding='utf-8'),
                              logging.StreamHandler(sys.stdout)])
log = logging.getLogger('con_delivery')

# ----------------------------------------------------------------------------
# 网格定义（任务书指定）
gA_core = [0.10, 0.145, 0.30, 0.60, 1.00, 1.50]
gA_C = [0.145, 0.30, 0.60, 1.00, 1.50]
gA_rep = [0.145, 0.30, 0.60, 1.00]

kappa_grid = [0.0, 0.25, 0.50, 0.75, 1.00]
tau_grid = [0.0, 0.25, 0.50, 0.75, 1.00]
tau_C = [0.0, 0.15, 0.50, 0.75, 1.00]
theta_grid = [0.0, 0.15, 0.50, 0.75, 1.00]
mu_grid = [0.30, 0.50, 0.80]

mu_sf = [0.30, 0.40, 0.50, 0.60, 0.80]
phi_sf = [0.50, 0.65, 0.80, 1.00]
resp_sf = [0.25, 0.50, 0.75]
leak_sf = [0.0, 0.10, 0.20, 0.30]
omit_sf = [0.0, 0.05, 0.10, 0.20]
univ_grid = [0.20, 0.30, 0.40, 0.50]
leak_grid = [0.10, 0.20, 0.30]
omit_grid = [0.10, 0.20]

CMIN = 0.30  # q * w * LS，P4/P5 基准

BASE = dict(mu_TM=0.50, phi_max=0.65, resp=0.50,
            design='existing', univ_rate=0.30, leakage=0.0, omit=0.0)
REPAIR = dict(mu_TM=0.80, phi_max=1.00, resp=0.75,
              design='existing', univ_rate=0.30, leakage=0.0, omit=0.0)

# 单因子锚点（各路一条可融资基准线）
ANCHORS = {
    'A': dict(gA=0.30, tau_K=0.15, theta=0.0, kappa=0.75),
    'B': dict(gA=0.30, tau_K=0.75, theta=0.0, kappa=0.0),
    'C': dict(gA=0.30, tau_K=0.50, theta=0.50, kappa=0.0),
}
FIN_MODE = {'A': 'kappa', 'B': 'tax', 'C': 'equity'}

COLS = ['agent', 'phase', 'route', 'financing_mode', 'gA', 'tau_K', 'theta',
        'theta_eff', 'kappa', 'mu_TM', 'phi_max', 'phi_base', 'resp',
        'transfer_design', 'univ_rate', 'transfer_leakage', 'coverage_omit',
        'flight_tau', 'flight_theta', 'tax_capture_erosion', 'eta', 'eta_theta',
        'theta_max', 'gov_loss', 'dCap', 'B_gov0', 'land0', 'transition_years',
        'phase2_success', 'Omega_min', 'minC', 'binding_gate', 'debt_crash',
        'social_crash', 'ledger_gap_max', 'A_end_over_GDP', 'B_end_over_GDP',
        'B_ratio_max', 'H_ratio_max',
        'tm_recipients_end', 'stress_peak']


def binding_gate(r):
    if r['omega_min'] < 1.0 - 1e-12:
        return 'omega'
    if r['minC'] < CMIN - 1e-12:
        return 'econ'
    if r['debt_crash']:
        return 'debt'
    if r['social_crash']:
        return 'social'
    if r['ledger_gap_max'] > 1e-8:
        return 'ledger'
    return 'none'


def run_one(route, phase, gA, tau_K, theta, kappa, mu_TM, phi_max, resp,
            design, univ_rate, leakage, omit):
    p = ChinaParams(
        financing_mode=FIN_MODE[route],
        gA=gA, tau_K=tau_K, theta=theta,
        approp_rate=kappa,
        mu_TM=mu_TM, phi_max=phi_max, resp=resp,
        transfer_design=design, univ_rate=univ_rate,
        transfer_leakage=leakage, coverage_omit=omit,
        chi_endog=False, sCap=0.0, trans_share=1.0, ration_finance=True, T=80,
    )
    r = simulate_china(p)
    A_end = float(r['A_t_arr'][-1]) / float(r['GDP'][-1]) if r['GDP'][-1] > 0 else np.nan
    row = dict(
        agent='con_delivery', phase=phase, route=route,
        financing_mode=FIN_MODE[route], gA=gA, tau_K=tau_K, theta=theta,
        theta_eff=float(r['theta_eff_arr'][-1]), kappa=kappa,
        mu_TM=mu_TM, phi_max=phi_max, phi_base=0.15, resp=resp,
        transfer_design=design, univ_rate=univ_rate,
        transfer_leakage=leakage, coverage_omit=omit,
        flight_tau=0.0, flight_theta=0.0, tax_capture_erosion=0.0,
        eta=0.40, eta_theta=0.0, theta_max=1.0, gov_loss=0.0,
        dCap=0.73, B_gov0=0.685, land0=0.036, transition_years=0,
        phase2_success=bool(r['phase2_success']),
        Omega_min=float(r['omega_min']), minC=float(r['minC']),
        binding_gate=binding_gate(r),
        debt_crash=bool(r['debt_crash']), social_crash=bool(r['social_crash']),
        ledger_gap_max=float(r['ledger_gap_max']),
        A_end_over_GDP=A_end, B_end_over_GDP=float(r['debt_ratio_end']),
        B_ratio_max=float(r['debt_ratio_max']), H_ratio_max=float(r['h_debt_ratio_max']),
        tm_recipients_end=float(r['tm_recipients_end']),
        stress_peak=float(r['stress_peak']),
    )
    return row


def main():
    t0 = time.time()
    rows = []
    n = 0

    def add(route, phase, gA, tau_K, theta, kappa, c):
        nonlocal n
        rows.append(run_one(route, phase, gA, tau_K, theta, kappa,
                             c['mu_TM'], c['phi_max'], c['resp'],
                             c['design'], c['univ_rate'], c['leakage'], c['omit']))
        n += 1

    # ---------- 阶段 1：单因子（三路锚点） ----------
    log.info('=== Phase 1: single-factor sweeps on anchors ===')
    for route, anc in ANCHORS.items():
        # mu_TM
        for v in mu_sf:
            c = dict(BASE); c['mu_TM'] = v
            add(route, 'sf_mu', anc['gA'], anc['tau_K'], anc['theta'], anc['kappa'], c)
        # phi_max
        for v in phi_sf:
            c = dict(BASE); c['phi_max'] = v
            add(route, 'sf_phi', anc['gA'], anc['tau_K'], anc['theta'], anc['kappa'], c)
        # resp
        for v in resp_sf:
            c = dict(BASE); c['resp'] = v
            add(route, 'sf_resp', anc['gA'], anc['tau_K'], anc['theta'], anc['kappa'], c)
        # leakage
        for v in leak_sf:
            c = dict(BASE); c['leakage'] = v
            add(route, 'sf_leak', anc['gA'], anc['tau_K'], anc['theta'], anc['kappa'], c)
        # coverage omit
        for v in omit_sf:
            c = dict(BASE); c['omit'] = v
            add(route, 'sf_omit', anc['gA'], anc['tau_K'], anc['theta'], anc['kappa'], c)
        # design: existing + universal × univ_rate
        c = dict(BASE)
        add(route, 'sf_design', anc['gA'], anc['tau_K'], anc['theta'], anc['kappa'], c)
        for v in univ_grid:
            c = dict(BASE); c['design'] = 'universal'; c['univ_rate'] = v
            add(route, 'sf_univ', anc['gA'], anc['tau_K'], anc['theta'], anc['kappa'], c)

    # ---------- 阶段 2：baseline（默认交付参数）全路由网格 ----------
    log.info('=== Phase 2: baseline full route grid ===')
    for gA in gA_core:
        for k in kappa_grid:
            add('A', 'baseline', gA, 0.15, 0.0, k, BASE)
    for gA in gA_core:
        for tau in tau_grid:
            for mu in mu_grid:
                c = dict(BASE); c['mu_TM'] = mu
                add('B', 'baseline', gA, tau, 0.0, 0.0, c)
    for gA in gA_C:
        for tau in tau_C:
            for th in theta_grid:
                for mu in mu_grid:
                    c = dict(BASE); c['mu_TM'] = mu
                    add('C', 'baseline', gA, tau, th, 0.0, c)

    # ---------- 阶段 3：repair（强交付修复） ----------
    log.info('=== Phase 3: repair (strong delivery) ===')
    for gA in gA_core:
        for k in kappa_grid:
            add('A', 'repair', gA, 0.15, 0.0, k, REPAIR)
    for gA in gA_core:
        for tau in tau_grid:
            add('B', 'repair', gA, tau, 0.0, 0.0, REPAIR)
    for gA in gA_C:
        for tau in tau_C:
            for th in theta_grid:
                add('C', 'repair', gA, tau, th, 0.0, REPAIR)

    # ---------- 阶段 4：leakage / 覆盖遗漏压力 ----------
    log.info('=== Phase 4: leakage + coverage-omit stress ===')
    for gA in gA_rep:
        for k in [0.25, 0.50, 0.75, 1.00]:
            for mu in mu_grid:
                for lk in leak_grid:
                    for om in omit_grid:
                        c = dict(BASE); c['mu_TM'] = mu; c['leakage'] = lk; c['omit'] = om
                        add('A', 'leakage', gA, 0.15, 0.0, k, c)
        for tau in [0.25, 0.50, 0.75, 1.00]:
            for mu in mu_grid:
                for lk in leak_grid:
                    for om in omit_grid:
                        c = dict(BASE); c['mu_TM'] = mu; c['leakage'] = lk; c['omit'] = om
                        add('B', 'leakage', gA, tau, 0.0, 0.0, c)
    for gA in [0.30, 0.60, 1.00]:
        for tau in [0.15, 0.50, 1.00]:
            for th in [0.15, 0.50, 1.00]:
                for mu in mu_grid:
                    for lk in leak_grid:
                        for om in omit_grid:
                            c = dict(BASE); c['mu_TM'] = mu; c['leakage'] = lk; c['omit'] = om
                            add('C', 'leakage', gA, tau, th, 0.0, c)

    # ---------- 阶段 5：universal 社会分红 ----------
    log.info('=== Phase 5: universal social dividend ===')
    for gA in gA_rep:
        for k in [0.25, 0.50, 0.75, 1.00]:
            for mu in mu_grid:
                for ur in univ_grid:
                    c = dict(BASE); c['mu_TM'] = mu; c['design'] = 'universal'; c['univ_rate'] = ur
                    add('A', 'universal', gA, 0.15, 0.0, k, c)
        for tau in [0.25, 0.50, 0.75, 1.00]:
            for mu in mu_grid:
                for ur in univ_grid:
                    c = dict(BASE); c['mu_TM'] = mu; c['design'] = 'universal'; c['univ_rate'] = ur
                    add('B', 'universal', gA, tau, 0.0, 0.0, c)
    for gA in [0.30, 0.60, 1.00]:
        for tau in [0.15, 0.50, 1.00]:
            for th in [0.15, 0.50, 1.00]:
                for mu in mu_grid:
                    for ur in univ_grid:
                        c = dict(BASE); c['mu_TM'] = mu; c['design'] = 'universal'; c['univ_rate'] = ur
                        add('C', 'universal', gA, tau, th, 0.0, c)

    df = pd.DataFrame(rows, columns=COLS)
    # 校验：账本闭合
    worst = df['ledger_gap_max'].max()
    log.info('runs=%d  ledger_gap_max=%.3e  elapsed=%.1fs', n, worst, time.time() - t0)
    assert worst <= 1e-8, f'ledger broken: {worst}'

    df.to_csv(os.path.join(OUT, 'constraint_grid.csv'), index=False, encoding='utf-8-sig')

    # ---------- frontier：每路 × gA × 阶段，最低可行融资杠杆 ----------
    front_rows = []
    for (route, gA, phase, design), sub in df.groupby(['route', 'gA', 'phase', 'transfer_design']):
        ok = sub[sub['phase2_success']]
        if route == 'A':
            lever = 'kappa'
            if len(ok):
                r = ok.loc[ok[lever].idxmin()]
                front_rows.append(dict(route=route, gA=gA, phase=phase, design=design,
                                       lever=lever, lever_min=float(r[lever]),
                                       Omega_min=float(r['Omega_min']), minC=float(r['minC']),
                                       mu_TM=r['mu_TM'], phi_max=r['phi_max'], resp=r['resp'],
                                       univ_rate=r['univ_rate'], leakage=r['transfer_leakage'],
                                       omit=r['coverage_omit'], status='pass'))
            else:
                r = sub.iloc[0]
                front_rows.append(dict(route=route, gA=gA, phase=phase, design=design,
                                       lever=lever, lever_min=np.nan,
                                       Omega_min=float(r['Omega_min']), minC=float(r['minC']),
                                       mu_TM=r['mu_TM'], phi_max=r['phi_max'], resp=r['resp'],
                                       univ_rate=r['univ_rate'], leakage=r['transfer_leakage'],
                                       omit=r['coverage_omit'], status='fail:' + r['binding_gate']))
        elif route == 'B':
            lever = 'tau_K'
            if len(ok):
                r = ok.loc[ok[lever].idxmin()]
                front_rows.append(dict(route=route, gA=gA, phase=phase, design=design,
                                       lever=lever, lever_min=float(r[lever]),
                                       Omega_min=float(r['Omega_min']), minC=float(r['minC']),
                                       mu_TM=r['mu_TM'], phi_max=r['phi_max'], resp=r['resp'],
                                       univ_rate=r['univ_rate'], leakage=r['transfer_leakage'],
                                       omit=r['coverage_omit'], status='pass'))
            else:
                r = sub.iloc[0]
                front_rows.append(dict(route=route, gA=gA, phase=phase, design=design,
                                       lever=lever, lever_min=np.nan,
                                       Omega_min=float(r['Omega_min']), minC=float(r['minC']),
                                       mu_TM=r['mu_TM'], phi_max=r['phi_max'], resp=r['resp'],
                                       univ_rate=r['univ_rate'], leakage=r['transfer_leakage'],
                                       omit=r['coverage_omit'], status='fail:' + r['binding_gate']))
        else:
            lever = 'theta'
            for tau in sorted(sub['tau_K'].unique()):
                sub_t = sub[sub['tau_K'] == tau]
                ok_t = sub_t[sub_t['phase2_success']]
                if len(ok_t):
                    r = ok_t.loc[ok_t[lever].idxmin()]
                    front_rows.append(dict(route=route, gA=gA, phase=phase, design=design,
                                           lever='tau_K=%.2f;theta' % tau, lever_min=float(r['theta']),
                                           Omega_min=float(r['Omega_min']), minC=float(r['minC']),
                                           mu_TM=r['mu_TM'], phi_max=r['phi_max'], resp=r['resp'],
                                           univ_rate=r['univ_rate'], leakage=r['transfer_leakage'],
                                           omit=r['coverage_omit'], status='pass'))
                else:
                    r = sub_t.iloc[0]
                    front_rows.append(dict(route=route, gA=gA, phase=phase, design=design,
                                           lever='tau_K=%.2f;theta' % tau, lever_min=np.nan,
                                           Omega_min=float(r['Omega_min']), minC=float(r['minC']),
                                           mu_TM=r['mu_TM'], phi_max=r['phi_max'], resp=r['resp'],
                                           univ_rate=r['univ_rate'], leakage=r['transfer_leakage'],
                                           omit=r['coverage_omit'], status='fail:' + r['binding_gate']))
    frontier = pd.DataFrame(front_rows)
    frontier.to_csv(os.path.join(OUT, 'frontier.csv'), index=False, encoding='utf-8-sig')

    # ---------- failures：全部未成功行 ----------
    fails = df[~df['phase2_success']].copy()
    fails.to_csv(os.path.join(OUT, 'failures.csv'), index=False, encoding='utf-8-sig')

    log.info('frontier rows=%d  failures=%d / total=%d', len(frontier), len(fails), len(df))
    # 摘要到日志
    summary = {
        'total_runs': int(len(df)),
        'pass': int(df['phase2_success'].sum()),
        'fail': int((~df['phase2_success']).sum()),
        'gate_counts': df['binding_gate'].value_counts().to_dict(),
        'minC_global': float(df['minC'].min()),
        'omega_min_global': float(df['Omega_min'].min()),
    }
    log.info('summary=%s', json.dumps(summary, ensure_ascii=False))
    with open(os.path.join(OUT, '_summary.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)


if __name__ == '__main__':
    main()

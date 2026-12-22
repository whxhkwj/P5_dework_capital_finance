# -*- coding: utf-8 -*-
"""
P5 main experiment Agent 2 — A/B/C 第一轮全网格运行脚本
=========================================================
独立运行：只读取本 agent 引擎副本与共享规范，不读其他 main/con agent 输出。

三路：
  A: financing_mode='kappa'  sCap=0 trans_share=1  tau=0.15
  B: financing_mode='tax'    theta=0
  C: financing_mode='equity'  theta,tau in [0,1]

输出（../outputs/）：
  A_grid.csv / B_grid.csv / C_grid.csv / failure_summary.csv / frontier_summary.csv
另写 params.json 与 logs/run.log。所有失败/不可行/崩溃/非单调点保留，不得剔除。
"""
import os, sys, json, time, traceback, csv, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'engine'))
import china_macro_model_p5 as M  # noqa: E402

OUT = os.path.join(ROOT, 'outputs')
LOGS = os.path.join(ROOT, 'logs')
os.makedirs(OUT, exist_ok=True)
os.makedirs(LOGS, exist_ok=True)

LOG_PATH = os.path.join(LOGS, 'run.log')

# ---------------------------------------------------------------- 网格定义
gA_core = [0.10, 0.145, 0.30, 0.60, 1.00, 1.50]
mu_core = [0.30, 0.50, 0.80]
phi_core = [0.50, 0.65, 0.80]
tau_core = [0.0, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 1.0]
theta_core = [0.0, 0.15, 0.30, 0.50, 0.75, 1.0]
kappa_core = [0.0, 0.25, 0.50, 0.75, 1.0]
univ_rates = [0.20, 0.30, 0.40]

# 基准默认（未指定参数沿用 P5 引擎 / P4 基线）
DEFAULTS = dict(
    phi_base=0.15, resp=0.50,
    transfer_leakage=0.0, coverage_omit=0.0,
    flight_tau=0.0, flight_theta=0.0, tax_capture_erosion=0.0,
    eta=0.40, eta_theta=0.0, theta_max=1.0, gov_loss=0.0,
    dCap=0.73, B_gov0=0.685, land0=0.036,
    transition_years=0,  # 第一轮：常数参数，无过渡路径
)

COLS = ['agent', 'route', 'financing_mode', 'gA', 'tau_K', 'theta', 'theta_eff',
        'kappa', 'mu_TM', 'phi_max', 'phi_base', 'resp', 'transfer_design',
        'univ_rate', 'transfer_leakage', 'coverage_omit', 'flight_tau',
        'flight_theta', 'tax_capture_erosion', 'eta', 'eta_theta', 'theta_max',
        'gov_loss', 'dCap', 'B_gov0', 'land0', 'transition_years',
        'phase2_success', 'Omega_min', 'minC', 'binding_gate', 'debt_crash',
        'social_crash', 'ledger_gap_max', 'A_end_over_GDP', 'B_end_over_GDP',
        'B_gov_ratio_max', 'H_debt_ratio_max', 'note']


def _gate(r):
    """按 spec §Required CSV columns 的 binding_gate 优先级判定。"""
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


def run_one(route, design, gA, tau, theta, kappa, mu, phi_max, univ_rate):
    kw = dict(
        financing_mode={'A': 'kappa', 'B': 'tax', 'C': 'equity'}[route],
        gA=gA, mu_TM=mu, phi_max=phi_max,
        sCap=0.0, trans_share=1.0, ration_finance=True,
        chi_endog=False,
        transfer_design=design, univ_rate=univ_rate,
        eta=DEFAULTS['eta'], eta_theta=DEFAULTS['eta_theta'],
        theta_max=DEFAULTS['theta_max'], gov_loss=DEFAULTS['gov_loss'],
        flight_tau=DEFAULTS['flight_tau'], flight_theta=DEFAULTS['flight_theta'],
        tax_capture_erosion=DEFAULTS['tax_capture_erosion'],
        dCap=DEFAULTS['dCap'], B_gov0=DEFAULTS['B_gov0'], land0=DEFAULTS['land0'],
        transfer_leakage=DEFAULTS['transfer_leakage'],
        coverage_omit=DEFAULTS['coverage_omit'],
    )
    if route == 'A':
        kw['tau_K'] = 0.15
        kw['approp_rate'] = kappa
    elif route == 'B':
        kw['tau_K'] = tau
        kw['theta'] = 0.0
    else:
        kw['tau_K'] = tau
        kw['theta'] = theta

    row = {c: '' for c in COLS}
    row.update(dict(
        agent='main_2', route=route, financing_mode=kw['financing_mode'],
        gA=gA, tau_K=(kw.get('tau_K', 0.0)), theta=theta, theta_eff=theta,
        kappa=kappa, mu_TM=mu, phi_max=phi_max, phi_base=DEFAULTS['phi_base'],
        resp=DEFAULTS['resp'], transfer_design=design, univ_rate=univ_rate,
        transfer_leakage=DEFAULTS['transfer_leakage'],
        coverage_omit=DEFAULTS['coverage_omit'],
        flight_tau=DEFAULTS['flight_tau'], flight_theta=DEFAULTS['flight_theta'],
        tax_capture_erosion=DEFAULTS['tax_capture_erosion'],
        eta=DEFAULTS['eta'], eta_theta=DEFAULTS['eta_theta'],
        theta_max=DEFAULTS['theta_max'], gov_loss=DEFAULTS['gov_loss'],
        dCap=DEFAULTS['dCap'], B_gov0=DEFAULTS['B_gov0'],
        land0=DEFAULTS['land0'], transition_years=DEFAULTS['transition_years'],
    ))
    try:
        p = M.ChinaParams(**kw)
        r = M.simulate_china(p)
        a_end_gdp = float(r['A_t_arr'][-1] / r['GDP'][-1]) if r['GDP'][-1] > 0 else math.nan
        row.update(dict(
            theta_eff=float(r['theta_eff_arr'][-1]),
            phase2_success=bool(r['phase2_success']),
            Omega_min=float(r['omega_min']),
            minC=float(r['minC']),
            binding_gate=_gate(r),
            debt_crash=bool(r['debt_crash']),
            social_crash=bool(r['social_crash']),
            ledger_gap_max=float(r['ledger_gap_max']),
            A_end_over_GDP=a_end_gdp,
            B_end_over_GDP=float(r['debt_ratio_end']),
            B_gov_ratio_max=float(r['debt_ratio_max']),
            H_debt_ratio_max=float(r['h_debt_ratio_max']),
            note='',
        ))
    except Exception as e:
        row.update(dict(
            phase2_success=False, Omega_min=math.nan, minC=math.nan,
            binding_gate='crash', debt_crash=False, social_crash=False,
            ledger_gap_max=math.nan, A_end_over_GDP=math.nan,
            B_end_over_GDP=math.nan, B_gov_ratio_max=math.nan,
            H_debt_ratio_max=math.nan,
            note='%s: %s' % (type(e).__name__, str(e)[:200]),
        ))
    return row


def build_grid(route):
    """返回 list of dict 参数组合，严格按 shared/p5_core_grids.md。"""
    cases = []
    if route == 'A':
        for gA in gA_core:
            for kappa in kappa_core:
                for mu in mu_core:
                    for phi in phi_core:
                        cases.append(dict(design='existing', gA=gA, tau=0.15,
                                          theta=0.0, kappa=kappa, mu=mu,
                                          phi_max=phi, univ_rate=math.nan))
                    for ur in univ_rates:
                        cases.append(dict(design='universal', gA=gA, tau=0.15,
                                          theta=0.0, kappa=kappa, mu=mu,
                                          phi_max=0.65, univ_rate=ur))
    elif route == 'B':
        for gA in gA_core:
            for tau in tau_core:
                for mu in mu_core:
                    for phi in phi_core:
                        cases.append(dict(design='existing', gA=gA, tau=tau,
                                          theta=0.0, kappa=math.nan, mu=mu,
                                          phi_max=phi, univ_rate=math.nan))
        for gA in [0.10, 0.30, 0.60, 1.00]:
            for tau in [0.0, 0.25, 0.50, 0.75, 1.0]:
                for mu in mu_core:
                    cases.append(dict(design='universal', gA=gA, tau=tau,
                                      theta=0.0, kappa=math.nan, mu=mu,
                                      phi_max=0.65, univ_rate=0.30))
    else:
        for gA in [0.145, 0.30, 0.60, 1.00, 1.50]:
            for tau in tau_core:
                for theta in theta_core:
                    for mu in mu_core:
                        cases.append(dict(design='existing', gA=gA, tau=tau,
                                          theta=theta, kappa=math.nan, mu=mu,
                                          phi_max=0.65, univ_rate=math.nan))
        for gA in [0.30, 0.60, 1.00]:
            for tau in [0.15, 0.30, 0.50, 1.0]:
                for theta in [0.15, 0.50, 1.0]:
                    for mu in mu_core:
                        cases.append(dict(design='universal', gA=gA, tau=tau,
                                          theta=theta, kappa=math.nan, mu=mu,
                                          phi_max=0.65, univ_rate=0.30))
    return cases


def main():
    t0 = time.time()
    log = open(LOG_PATH, 'w', encoding='utf-8')

    def emit(msg):
        print(msg)
        log.write(msg + '\n')
        log.flush()

    emit('P5 main_2 run_grid start %s' % time.strftime('%Y-%m-%d %H:%M:%S'))
    all_rows = {'A': [], 'B': [], 'C': []}
    counts = {}
    for route in ['A', 'B', 'C']:
        cases = build_grid(route)
        emit('route %s: %d cases' % (route, len(cases)))
        n_ok = 0
        for i, c in enumerate(cases):
            row = run_one(route, c['design'], c['gA'], c['tau'], c['theta'],
                          c['kappa'], c['mu'], c['phi_max'], c['univ_rate'])
            all_rows[route].append(row)
            if row['phase2_success']:
                n_ok += 1
            if (i + 1) % 100 == 0:
                emit('  %s progress %d/%d (success %d)' % (route, i + 1, len(cases), n_ok))
        counts[route] = dict(n=len(cases), success=n_ok)
        emit('route %s done: %d total, %d success' % (route, len(cases), n_ok))

    # ---- 写主 CSV
    for route, fname in [('A', 'A_grid.csv'), ('B', 'B_grid.csv'), ('C', 'C_grid.csv')]:
        with open(os.path.join(OUT, fname), 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            w.writeheader()
            for row in all_rows[route]:
                w.writerow(row)

    # ---- failure_summary.csv：按 route / design / gA 聚合
    gate_names = ['omega', 'econ', 'debt', 'social', 'ledger', 'crash']
    fail_rows = []
    for route in ['A', 'B', 'C']:
        rows = all_rows[route]
        designs = sorted({r['transfer_design'] for r in rows})
        for design in designs:
            sub = [r for r in rows if r['transfer_design'] == design]
            gAs = sorted({r['gA'] for r in sub})
            for gA in gAs:
                ss = [r for r in sub if r['gA'] == gA]
                cnt = {g: sum(1 for r in ss if r['binding_gate'] == g) for g in gate_names}
                n_success = sum(1 for r in ss if r['phase2_success'])
                n_debt = sum(1 for r in ss if str(r['debt_crash']) == 'True')
                n_soc = sum(1 for r in ss if str(r['social_crash']) == 'True')
                fail_rows.append(dict(route=route, design=design, gA=gA,
                                      n_total=len(ss), n_success=n_success,
                                      n_debt_crash=n_debt, n_social_crash=n_soc,
                                      **{'gate_' + g: cnt[g] for g in gate_names}))
    fs_cols = ['route', 'design', 'gA', 'n_total', 'n_success', 'n_debt_crash',
               'n_social_crash'] + ['gate_' + g for g in gate_names]
    with open(os.path.join(OUT, 'failure_summary.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fs_cols)
        w.writeheader()
        for r in fail_rows:
            w.writerow(r)

    # ---- frontier_summary.csv：每 (design, mu, gA) 最低通过政策；C 角点与 B 100% 税极限单列
    fr_cols = ['route', 'gA', 'design', 'mu_TM', 'phi_max', 'univ_rate',
               'policy', 'policy_value', 'Omega_min', 'minC', 'binding_gate',
               'debt_crash', 'social_crash', 'ledger_gap_max',
               'A_end_over_GDP', 'B_end_over_GDP', 'note']
    frontier = []
    policy_of = {'A': 'kappa', 'B': 'tau_K', 'C': 'theta'}
    for route in ['A', 'B', 'C']:
        rows = all_rows[route]
        for design in sorted({r['transfer_design'] for r in rows}):
            for mu in sorted({r['mu_TM'] for r in rows if r['transfer_design'] == design}):
                for gA in sorted({r['gA'] for r in rows
                                  if r['transfer_design'] == design and r['mu_TM'] == mu}):
                    ss = [r for r in rows if r['transfer_design'] == design
                          and r['mu_TM'] == mu and r['gA'] == gA]
                    pol = policy_of[route]
                    passed = [r for r in ss if r['phase2_success']]
                    if passed:
                        best = min(passed, key=lambda r: float(r[pol]))
                        frontier.append(dict(
                            route=route, gA=gA, design=design, mu_TM=mu,
                            phi_max=best['phi_max'], univ_rate=best['univ_rate'],
                            policy=pol, policy_value=float(best[pol]),
                            Omega_min=best['Omega_min'], minC=best['minC'],
                            binding_gate=best['binding_gate'],
                            debt_crash=best['debt_crash'], social_crash=best['social_crash'],
                            ledger_gap_max=best['ledger_gap_max'],
                            A_end_over_GDP=best['A_end_over_GDP'],
                            B_end_over_GDP=best['B_end_over_GDP'], note='min_pass'))
                    else:
                        frontier.append(dict(
                            route=route, gA=gA, design=design, mu_TM=mu,
                            phi_max=ss[0]['phi_max'], univ_rate=ss[0]['univ_rate'],
                            policy=pol, policy_value=math.nan,
                            Omega_min=math.nan, minC=math.nan, binding_gate='none',
                            debt_crash=False, social_crash=False, ledger_gap_max=math.nan,
                            A_end_over_GDP=math.nan, B_end_over_GDP=math.nan,
                            note='no_pass'))
    # B：100% 税极限（tau=1）逐 gA/mu/phi
    for r in all_rows['B']:
        if abs(float(r['tau_K']) - 1.0) < 1e-9:
            frontier.append(dict(
                route='B', gA=r['gA'], design=r['transfer_design'], mu_TM=r['mu_TM'],
                phi_max=r['phi_max'], univ_rate=r['univ_rate'], policy='tau_K',
                policy_value=1.0, Omega_min=r['Omega_min'], minC=r['minC'],
                binding_gate=r['binding_gate'], debt_crash=r['debt_crash'],
                social_crash=r['social_crash'], ledger_gap_max=r['ledger_gap_max'],
                A_end_over_GDP=r['A_end_over_GDP'], B_end_over_GDP=r['B_end_over_GDP'],
                note='tax_limit_100pct'))
    # C：角点 (tau,theta) = (1,1),(1,0),(0,1),(0.15,1)
    corner_set = {(1.0, 1.0), (1.0, 0.0), (0.0, 1.0), (0.15, 1.0)}
    for r in all_rows['C']:
        key = (round(float(r['tau_K']), 9), round(float(r['theta']), 9))
        if key in corner_set:
            frontier.append(dict(
                route='C', gA=r['gA'], design=r['transfer_design'], mu_TM=r['mu_TM'],
                phi_max=r['phi_max'], univ_rate=r['univ_rate'], policy='theta',
                policy_value=float(r['theta']), Omega_min=r['Omega_min'],
                minC=r['minC'], binding_gate=r['binding_gate'],
                debt_crash=r['debt_crash'], social_crash=r['social_crash'],
                ledger_gap_max=r['ledger_gap_max'],
                A_end_over_GDP=r['A_end_over_GDP'], B_end_over_GDP=r['B_end_over_GDP'],
                note='corner_tau%.2f_theta%.2f' % key))
    with open(os.path.join(OUT, 'frontier_summary.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fr_cols)
        w.writeheader()
        for r in frontier:
            w.writerow(r)

    # ---- params.json
    params = dict(
        agent='main_2',
        run_time=time.strftime('%Y-%m-%d %H:%M:%S'),
        grid=dict(gA_core=gA_core, mu_core=mu_core, phi_max_core=phi_core,
                  tau_core=tau_core, theta_core=theta_core, kappa_core=kappa_core,
                  univ_rates=univ_rates),
        defaults=DEFAULTS,
        counts=counts,
        engine='engine/china_macro_model_p5.py',
        ledger_requirement='ledger_gap_max <= 1e-8',
        note='Round 1 constant-parameter grid; no transition paths. Failures retained.',
    )
    with open(os.path.join(ROOT, 'params.json'), 'w', encoding='utf-8') as f:
        json.dump(params, f, ensure_ascii=False, indent=2)

    # ---- 控制台汇总
    emit('=== summary ===')
    for route in ['A', 'B', 'C']:
        rows = all_rows[route]
        ng = {g: sum(1 for r in rows if r['binding_gate'] == g) for g in gate_names}
        emit('route %s total=%d success=%d gates=%s' % (route, len(rows),
              counts[route]['success'], ng))
    # ledger 硬条件检查
    worst = max((abs(float(r['ledger_gap_max'])) for route in all_rows.values()
                 for r in route if not math.isnan(float(r['ledger_gap_max']))), default=0.0)
    emit('worst ledger_gap_max = %.3e (requirement <= 1e-8)' % worst)
    emit('elapsed %.1fs' % (time.time() - t0))
    log.close()


if __name__ == '__main__':
    main()

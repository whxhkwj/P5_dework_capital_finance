# -*- coding: utf-8 -*-
"""
P5 con_fiscal agent — 财政/债务/宏观稳定约束网格
=================================================
在 A(kappa)/B(tax)/C(equity) 三路融资网格上叠加财政/债务约束：
  dCap, B_gov0, land0, landDecay, softRatio, hCap；
并扫描紧财政 / 基准 / 宽松三档组合。

严格遵守 P5_model_spec.md：
  * tax/equity 模式不重复计入 P4 tax/levy/κY；
  * 每行记录 ledger_gap_max（断言 <= 1e-8）；
  * 保留全部失败/崩溃/边界/非单调行，不删失败点。

输出（agents/con_fiscal/ 下）：
  outputs/constraint_grid.csv  全网格（含失败）
  outputs/frontier.csv         各路线 × gA × mu 的最低通过融资水平
  outputs/failures.csv         phase2_success=False 子集（含失败门标注）
  logs/run.log
"""
import os, sys, json, itertools, time, datetime
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE_DIR = os.path.join(ROOT, 'engine')
sys.path.insert(0, ENGINE_DIR)
import china_macro_model_p5 as M  # noqa: E402

OUT = os.path.join(ROOT, 'outputs')
FIG = os.path.join(ROOT, 'figs')
LOG = os.path.join(ROOT, 'logs')
for d in (OUT, FIG, LOG):
    os.makedirs(d, exist_ok=True)

LOG_PATH = os.path.join(LOG, 'run.log')
_logf = open(LOG_PATH, 'a', encoding='utf-8')
def log(msg):
    line = f'[{datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] {msg}'
    print(line)
    _logf.write(line + '\n'); _logf.flush()

# ----------------------------------------------------------------------------
# 基准财政束（P5 基准：sCap=0, trans_share=1, ration_finance=True, chi_endog=False）
# ----------------------------------------------------------------------------
FISCAL_BASE = dict(
    dCap=0.73, B_gov0=0.685, land0=0.036, landDecay=0.03,
    softRatio=0.50, hCap=0.05,
)
COMMON = dict(
    sCap=0.0, trans_share=1.0, ration_finance=True, chi_endog=False,
    transfer_design='existing', univ_rate=0.30,
    phi_max=0.65, phi_base=0.15, resp=0.50,
    transfer_leakage=0.0, coverage_omit=0.0,
    flight_tau=0.0, flight_theta=0.0, tax_capture_erosion=0.0,
    eta=0.40, eta_theta=0.0, theta_max=1.0, gov_loss=0.0,
    transition_years=0,
)

# 三档命名组合（任务指定）
NAMED = {
    'tight':    dict(dCap=0.70, B_gov0=0.75, land0=0.010, landDecay=0.03, softRatio=0.50, hCap=0.05),
    'baseline': dict(FISCAL_BASE),
    'loose':    dict(dCap=0.85, B_gov0=0.60, land0=0.036, landDecay=0.03, softRatio=0.50, hCap=0.05),
}

# 财政敏感性扫描清单（任务指定）
DCAP_GRID   = [0.70, 0.73, 0.78, 0.85]
B0_GRID     = [0.60, 0.685, 0.75]
LAND0_GRID  = [0.00, 0.02, 0.036]
LANDDECAY_GRID = [0.00, 0.03, 0.06]
SOFT_GRID   = [0.00, 0.25, 0.50]
HCAP_GRID   = [0.02, 0.05, 0.10]

# 路线融资网格
GA_CORE   = [0.10, 0.145, 0.30, 0.60, 1.00, 1.50]
MU_CORE   = [0.30, 0.50, 0.80]
KAPPA_GRID = [0.00, 0.25, 0.50, 0.75, 1.00]
TAU_GRID_B = [0.00, 0.15, 0.30, 0.50, 0.75, 1.00]   # B 路资本收入税
TAU_GRID_C = [0.00, 0.15, 0.50, 0.75, 1.00]         # C 路资本税+股权
THETA_GRID = [0.00, 0.15, 0.50, 0.75, 1.00]
GA_C       = [0.145, 0.30, 0.60, 1.00, 1.50]

# 财政敏感性锚点（gA=0.30, mu=0.50；弱/基准/强三档融资）
ANCHORS = {
    'A': [{'kappa': 0.25}, {'kappa': 0.50}, {'kappa': 1.00}],
    'B': [{'tau_K': 0.15}, {'tau_K': 0.50}, {'tau_K': 1.00}],
    'C': [{'tau_K': 0.15, 'theta': 0.15},
          {'tau_K': 0.50, 'theta': 0.50},
          {'tau_K': 1.00, 'theta': 1.00}],
}

COLS = [
    'agent', 'route', 'run_group', 'combo_label', 'financing_mode',
    'gA', 'tau_K', 'theta', 'theta_eff', 'kappa', 'mu_TM',
    'phi_max', 'phi_base', 'resp', 'transfer_design', 'univ_rate',
    'transfer_leakage', 'coverage_omit', 'flight_tau', 'flight_theta',
    'tax_capture_erosion', 'eta', 'eta_theta', 'theta_max', 'gov_loss',
    'dCap', 'B_gov0', 'land0', 'landDecay', 'softRatio', 'hCap',
    'transition_years', 'phase2_success', 'Omega_min', 'minC', 'Cmin',
    'binding_gate', 'debt_crash', 'social_crash', 'ledger_gap_max',
    'A_end_over_GDP', 'B_end_over_GDP', 'B_max_over_GDP',
    'deficit_max', 'unfin_gap_max', 'h_debt_ratio_end', 'h_debt_ratio_max',
    'omega_min_t', 'stress_peak', 'at_boundary',
]


def make_params(route, gA, mu, fisc, fin):
    """fin: dict(kappa=) / dict(tau_K=) / dict(tau_K=,theta=)"""
    kw = dict(COMMON)
    kw.update(fisc)
    kw.update(gA=gA, mu_TM=mu)
    if route == 'A':
        kw.update(financing_mode='kappa', approp_rate=fin['kappa'],
                  tau_K=0.15, theta=0.0)
    elif route == 'B':
        kw.update(financing_mode='tax', tau_K=fin['tau_K'], theta=0.0)
    else:
        kw.update(financing_mode='equity', tau_K=fin['tau_K'], theta=fin['theta'])
    return M.ChinaParams(**kw)


def binding_gate(r, cmin):
    if not np.isfinite(r['omega_min']) and r['omega_min'] < 1.0:
        return 'omega'
    if r['omega_min'] < 1.0 - 1e-12:
        return 'omega'
    if r['minC'] < cmin - 1e-12:
        return 'econ'
    if r['debt_crash']:
        return 'debt'
    if r['social_crash']:
        return 'social'
    if r['ledger_gap_max'] > 1e-8:
        return 'ledger'
    return 'none'


def run_one(route, gA, mu, fisc, fin, run_group, combo_label):
    p = make_params(route, gA, mu, fisc, fin)
    r = M.simulate_china(p)
    cmin = float(r['Cmin'])
    om = r['omega_min']
    A_end = float(r['A_t_arr'][-1] / r['GDP'][-1]) if r['GDP'][-1] > 0 else np.nan
    # 边界标记：融资参数落在网格端点
    fin_edge = False
    if route == 'A':
        fin_edge = fin['kappa'] in (KAPPA_GRID[0], KAPPA_GRID[-1])
    elif route == 'B':
        fin_edge = fin['tau_K'] in (TAU_GRID_B[0], TAU_GRID_B[-1])
    else:
        fin_edge = (fin['tau_K'] in (TAU_GRID_C[0], TAU_GRID_C[-1]) or
                    fin['theta'] in (THETA_GRID[0], THETA_GRID[-1]))
    row = {
        'agent': 'con_fiscal', 'route': route, 'run_group': run_group,
        'combo_label': combo_label, 'financing_mode': p.financing_mode,
        'gA': gA, 'tau_K': float(r['tau_K']), 'theta': float(r['theta']),
        'theta_eff': float(r['theta_eff_arr'][-1]),
        'kappa': float(p.approp_rate), 'mu_TM': mu,
        'phi_max': p.phi_max, 'phi_base': p.phi_base, 'resp': p.resp,
        'transfer_design': p.transfer_design, 'univ_rate': p.univ_rate,
        'transfer_leakage': p.transfer_leakage, 'coverage_omit': p.coverage_omit,
        'flight_tau': p.flight_tau, 'flight_theta': p.flight_theta,
        'tax_capture_erosion': p.tax_capture_erosion, 'eta': p.eta,
        'eta_theta': p.eta_theta, 'theta_max': p.theta_max, 'gov_loss': p.gov_loss,
        'dCap': p.dCap, 'B_gov0': p.B_gov0, 'land0': p.land0,
        'landDecay': p.landDecay, 'softRatio': p.softRatio, 'hCap': p.hCap,
        'transition_years': p.transition_years,
        'phase2_success': bool(r['phase2_success']),
        'Omega_min': float(om) if np.isfinite(om) else float('inf'),
        'minC': float(r['minC']), 'Cmin': cmin,
        'binding_gate': binding_gate(r, cmin),
        'debt_crash': bool(r['debt_crash']), 'social_crash': bool(r['social_crash']),
        'ledger_gap_max': float(r['ledger_gap_max']),
        'A_end_over_GDP': A_end,
        'B_end_over_GDP': float(r['debt_ratio_end']),
        'B_max_over_GDP': float(r['debt_ratio_max']),
        'deficit_max': float(r['deficit_max']),
        'unfin_gap_max': float(r['unfin_gap_max']),
        'h_debt_ratio_end': float(r['h_debt_ratio_end']),
        'h_debt_ratio_max': float(r['h_debt_ratio_max']),
        'omega_min_t': int(r['omega_min_t']),
        'stress_peak': float(r['stress_peak']),
        'at_boundary': int(fin_edge),
    }
    return row


def main():
    t0 = time.time()
    log('=== P5 con_fiscal constraint grid start ===')
    rows = []

    # ---- 1. 路线融资网格（基准财政束）----
    log('[group] route_grid: A kappa / B tax / C equity @ baseline fiscal')
    # A
    for gA, k, mu in itertools.product(GA_CORE, KAPPA_GRID, MU_CORE):
        rows.append(run_one('A', gA, mu, FISCAL_BASE, {'kappa': k},
                             'route_grid', 'baseline'))
    # B
    for gA, t, mu in itertools.product(GA_CORE, TAU_GRID_B, MU_CORE):
        rows.append(run_one('B', gA, mu, FISCAL_BASE, {'tau_K': t},
                             'route_grid', 'baseline'))
    # C
    for gA, t, th, mu in itertools.product(GA_C, TAU_GRID_C, THETA_GRID, MU_CORE):
        rows.append(run_one('C', gA, mu, FISCAL_BASE, {'tau_K': t, 'theta': th},
                             'route_grid', 'baseline'))
    log(f'route_grid rows = {len(rows)}')

    # ---- 2. 财政敏感性：dCap × B_gov0（锚点融资）----
    log('[group] dCap x B_gov0 sweep')
    n0 = len(rows)
    for route, anchors in ANCHORS.items():
        for fin in anchors:
            for dcap, b0 in itertools.product(DCAP_GRID, B0_GRID):
                fisc = dict(FISCAL_BASE, dCap=dcap, B_gov0=b0)
                rows.append(run_one(route, 0.30, 0.50, fisc, fin,
                                    'dCap_B0', 'baseline'))
    log(f'dCap/B0 rows = {len(rows) - n0}')

    # ---- 3. 土地财政：land0 × landDecay ----
    log('[group] land0 x landDecay sweep')
    n0 = len(rows)
    for route, anchors in ANCHORS.items():
        for fin in anchors:
            for l0, ld in itertools.product(LAND0_GRID, LANDDECAY_GRID):
                fisc = dict(FISCAL_BASE, land0=l0, landDecay=ld)
                rows.append(run_one(route, 0.30, 0.50, fisc, fin,
                                    'land', 'baseline'))
    log(f'land rows = {len(rows) - n0}')

    # ---- 4. 软预算/软债：softRatio × hCap ----
    log('[group] softRatio x hCap sweep')
    n0 = len(rows)
    for route, anchors in ANCHORS.items():
        for fin in anchors:
            for sr, hc in itertools.product(SOFT_GRID, HCAP_GRID):
                fisc = dict(FISCAL_BASE, softRatio=sr, hCap=hc)
                rows.append(run_one(route, 0.30, 0.50, fisc, fin,
                                    'soft_h', 'baseline'))
    log(f'soft/h rows = {len(rows) - n0}')

    # ---- 5. 命名组合：tight / baseline / loose ----
    log('[group] named bundles tight/baseline/loose')
    n0 = len(rows)
    for route, anchors in ANCHORS.items():
        for fin in anchors:
            for label, fisc in NAMED.items():
                rows.append(run_one(route, 0.30, 0.50, dict(fisc), fin,
                                    'named', label))
    log(f'named rows = {len(rows) - n0}')

    # ---- 写全网格 CSV ----
    import csv
    grid_path = os.path.join(OUT, 'constraint_grid.csv')
    with open(grid_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for row in rows:
            w.writerow(row)

    # ---- 账本验收硬条件 ----
    gaps = np.array([r['ledger_gap_max'] for r in rows])
    max_gap = float(gaps.max())
    log(f'TOTAL rows = {len(rows)}; ledger_gap_max over grid = {max_gap:.3e}')
    assert max_gap <= 1e-8, f'ledger closure broken: {max_gap}'

    # ---- failures.csv ----
    fails = [r for r in rows if not r['phase2_success']]
    with open(os.path.join(OUT, 'failures.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in fails:
            w.writerow(r)
    log(f'failures rows = {len(fails)}')

    # ---- frontier.csv：路线 × gA × mu 的最低通过融资水平（route_grid 基准财政）----
    fr_cols = ['route', 'gA', 'mu_TM', 'param', 'pass_min', 'n_pass', 'n_total',
              'Omega_min_at_pass', 'minC_at_pass', 'B_max_over_GDP',
              'deficit_max', 'ledger_gap_max', 'binding_gate']
    frontier = []
    rg = [r for r in rows if r['run_group'] == 'route_grid']
    for route in ('A', 'B', 'C'):
        sub = [r for r in rg if r['route'] == route]
        for gA in sorted({r['gA'] for r in sub}):
            for mu in sorted({r['mu_TM'] for r in sub}):
                ss = [r for r in sub if r['gA'] == gA and r['mu_TM'] == mu]
                if route == 'A':
                    pname, pkey = 'kappa', 'kappa'
                elif route == 'B':
                    pname, pkey = 'tau_K', 'tau_K'
                else:
                    pname, pkey = 'tau_K', 'tau_K'  # C 先报 tau 最小；theta 另列
                passed = [r for r in ss if r['phase2_success']]
                if passed:
                    pmin = min(r[pkey] for r in passed)
                    at = next(r for r in passed if r[pkey] == pmin)
                    frontier.append({
                        'route': route, 'gA': gA, 'mu_TM': mu, 'param': pname,
                        'pass_min': pmin, 'n_pass': len(passed), 'n_total': len(ss),
                        'Omega_min_at_pass': at['Omega_min'], 'minC_at_pass': at['minC'],
                        'B_max_over_GDP': at['B_max_over_GDP'],
                        'deficit_max': at['deficit_max'],
                        'ledger_gap_max': at['ledger_gap_max'],
                        'binding_gate': at['binding_gate'],
                    })
                else:
                    frontier.append({
                        'route': route, 'gA': gA, 'mu_TM': mu, 'param': pname,
                        'pass_min': np.nan, 'n_pass': 0, 'n_total': len(ss),
                        'Omega_min_at_pass': np.nan, 'minC_at_pass': np.nan,
                        'B_max_over_GDP': np.nan, 'deficit_max': np.nan,
                        'ledger_gap_max': np.nan, 'binding_gate': 'none',
                    })
                if route == 'C':  # C 再补 theta 最小通过值
                    passed_th = [r for r in ss if r['phase2_success']]
                    if passed_th:
                        thmin = min(r['theta'] for r in passed_th)
                        at = next(r for r in passed_th if r['theta'] == thmin)
                        frontier.append({
                            'route': 'C', 'gA': gA, 'mu_TM': mu, 'param': 'theta',
                            'pass_min': thmin, 'n_pass': len(passed_th), 'n_total': len(ss),
                            'Omega_min_at_pass': at['Omega_min'], 'minC_at_pass': at['minC'],
                            'B_max_over_GDP': at['B_max_over_GDP'],
                            'deficit_max': at['deficit_max'],
                            'ledger_gap_max': at['ledger_gap_max'],
                            'binding_gate': at['binding_gate'],
                        })
    with open(os.path.join(OUT, 'frontier.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fr_cols)
        w.writeheader()
        for r in frontier:
            w.writerow(r)

    # ---- 汇总打印 ----
    log(f'frontier rows = {len(frontier)}')
    succ = [r for r in rows if r['phase2_success']]
    log(f'success overall = {len(succ)}/{len(rows)}')
    by_gate = {}
    for r in rows:
        by_gate[r['binding_gate']] = by_gate.get(r['binding_gate'], 0) + 1
    log(f'binding gate counts: {by_gate}')
    debt = [r for r in rows if r['debt_crash']]
    log(f'debt_crash rows = {len(debt)}; social_crash = '
        f'{sum(r["social_crash"] for r in rows)}')
    log(f'elapsed = {time.time() - t0:.1f}s')
    log('=== grid run complete ===')
    _logf.close()


if __name__ == '__main__':
    main()

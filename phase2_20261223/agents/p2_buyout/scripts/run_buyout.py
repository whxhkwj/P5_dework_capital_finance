# -*- coding: utf-8 -*-
"""
P5 Phase 2, Agent 2: 公共所有权/买断过渡 —— 全网格运行器
=========================================================
复跑方式：
    python3 scripts/run_buyout.py

输出（全部在本 Agent 目录内）：
    outputs/zoo_rows.csv      严格 schema 主表
    outputs/model_grid.csv    全网格（含额外诊断列）
    outputs/paths.csv         代表路径逐年时间序列
    outputs/failures.csv      失败/角点/非单调样本
    figs/*.png                ≥3 图
    logs/run.log              运行日志
    params.json               校准与情景参数
    report.md                 结构化报告
    SHA256SUMS.txt            交付物哈希
"""
import os, sys, json, hashlib, csv, itertools, warnings
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
AGENT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(AGENT, 'engine'))

import buyout_model as bm  # noqa: E402

warnings.filterwarnings('ignore')

OUT = os.path.join(AGENT, 'outputs')
FIG = os.path.join(AGENT, 'figs')
LOG = os.path.join(AGENT, 'logs')
for d in (OUT, FIG, LOG):
    os.makedirs(d, exist_ok=True)

T_YEARS = 35
MODEL = 'buyout_v1'
AGENT_ID = 'p2_buyout'

# ---------------------------------------------------------------------------
# 日志
# ---------------------------------------------------------------------------
log_lines = []
def log(msg):
    line = str(msg)
    log_lines.append(line)
    print(line)

# ---------------------------------------------------------------------------
# 网格定义（spec §2.2 / §3.1）
# ---------------------------------------------------------------------------
ORDERS = ['tax-first', 'buyout-first', 'mixed', 'expropriation']
HORIZONS = [1, 5, 10, 20, 30]
PREMIUMS = [0.0, 0.15, 0.30]
THETA_STARS = [0.5, 1.0]
GAS = [0.10, 0.30, 0.60]
CALS = ['low', 'base', 'high']
TAU_POSTS = [0.0, 0.15]
TERMINALS_STEADY = ['T_tax', 'T_equity', 'T_mixed', 'T_dual']

ZOO_COLS = ['agent', 'model', 'scenario', 'calibration', 'route', 'terminal',
            'policy_order', 'gA', 'tau_K', 'theta', 'buyout_year', 'T',
            'viable', 'phase2_success', 'Omega_min', 'minC', 'A_end_over_GDP',
            'K_end_over_GDP', 'I_end_over_GDP', 'Y_end_index',
            'C_min_over_Cmin', 'debt_end_over_GDP', 'inflation_max',
            'governance_cost', 'q_effective', 'tax_base_over_GDP',
            'coverage_end', 'legitimacy_pass', 'ledger_gap_max',
            'binding_gate', 'notes']

EXTRA_COLS = ['debt_peak', 'inflation_max', 'q_admin_end', 'q_reloc_end',
              'q_gov_end', 'credibility_end', 'cooperation', 'fund_neg',
              'buyout_done', 'non_monotonic', 'premium', 'tau_post',
              'theta_star', 'debt_trap', 'debt_crash', 'infl_crash',
              'cons_breach']

GRID_COLS = ZOO_COLS + EXTRA_COLS


def _f(x):
    """数值清洗：NaN/inf -> NA 字符串。"""
    if x is None:
        return 'NA'
    try:
        v = float(x)
    except (TypeError, ValueError):
        return str(x)
    if not np.isfinite(v):
        return 'NA'
    return v


def row_from_result(res, route, terminal, scenario, policy_order, buyout_year,
                    notes=''):
    row = {
        'agent': AGENT_ID, 'model': MODEL, 'scenario': scenario,
        'calibration': res['calibration'], 'route': route, 'terminal': terminal,
        'policy_order': policy_order, 'gA': res['gA'],
        'tau_K': _f(res['tau'][-1]), 'theta': _f(res['theta'][-1]),
        'buyout_year': buyout_year, 'T': res['T'],
        'viable': bool(res['viable']),
        'phase2_success': bool(res['phase2_success']),
        'Omega_min': _f(res['Omega_min']), 'minC': _f(res['minC']),
        'A_end_over_GDP': _f(res['A_end_over_GDP']),
        'K_end_over_GDP': _f(res['K_end_over_GDP']),
        'I_end_over_GDP': _f(res['I_end_over_GDP']),
        'Y_end_index': _f(res['Y_end_index']),
        'C_min_over_Cmin': _f(res['minC'] / res['Cmin']),
        'debt_end_over_GDP': _f(res['debt_end']),
        'inflation_max': _f(res['infl_max']),
        'governance_cost': _f(res['gov_cost_end']),
        'q_effective': _f(res['q_effective']),
        'tax_base_over_GDP': _f(res['tax_base_end']),
        'coverage_end': _f(res['coverage_end']),
        'legitimacy_pass': bool(res['legitimacy_pass']),
        'ledger_gap_max': _f(res['ledger_gap_max']),
        'binding_gate': res['binding_gate'], 'notes': notes,
    }
    for c in EXTRA_COLS:
        row[c] = {
            'debt_peak': _f(res['debt_peak']),
            'inflation_max': _f(res['infl_max']),
            'q_admin_end': _f(res['q_admin'][-1]),
            'q_reloc_end': _f(res['q_reloc'][-1]),
            'q_gov_end': _f(res['q_gov'][-1]),
            'credibility_end': _f(res['credibility_end']),
            'cooperation': bool(res['cooperation']),
            'fund_neg': bool(res['fund_neg']),
            'buyout_done': bool(res['buyout_done']),
            'non_monotonic': res['non_monotonic'],
            'premium': _f(res['premium']), 'tau_post': _f(res['tau_post']),
            'theta_star': _f(res['theta_star']),
            'debt_trap': bool(res['debt_trap']),
            'debt_crash': bool(res['debt_crash']),
            'infl_crash': bool(res['infl_crash']),
            'cons_breach': bool(res['cons_breach']),
        }[c]
    return row


def run_route_A():
    """A 路：Phase1 冻结基准（κ 模式），仅作需求基准，不作结构结论。"""
    import china_macro_model_p5 as p1
    rows = []
    for gA in GAS:
        p = p1.ChinaParams(financing_mode='kappa', approp_rate=0.5,
                           tau_K=0.15, theta=0.0, mu_TM=0.50, gA=gA,
                           transfer_design='existing')
        r = p1.simulate_china(p)
        row = {
            'agent': AGENT_ID, 'model': MODEL,
            'scenario': f'phase1_benchmark_kappa0.5_gA{gA}',
            'calibration': 'base', 'route': 'A', 'terminal': 'NA',
            'policy_order': 'NA', 'gA': gA,
            'tau_K': 0.15, 'theta': 0.0, 'buyout_year': 'NA', 'T': p.T,
            'viable': bool(not r['debt_crash'] and not r['econ_crash']
                           and not r['social_crash']),
            'phase2_success': bool(r['phase2_success']),
            'Omega_min': _f(r['omega_min']), 'minC': _f(r['minC']),
            'A_end_over_GDP': _f(r['A_t_arr'][-1] / r['GDP'][-1]),
            'K_end_over_GDP': 'NA', 'I_end_over_GDP': 'NA',
            'Y_end_index': 1.0,
            'C_min_over_Cmin': _f(r['minC'] / r['Cmin']),
            'debt_end_over_GDP': _f(r['debt_ratio_end']),
            'inflation_max': 'NA', 'governance_cost': _f(r['gov_loss']),
            'q_effective': _f(r['tax_capture'][-1]),
            'tax_base_over_GDP': 'NA',
            'coverage_end': 'NA',
            'legitimacy_pass': 'NA',
            'ledger_gap_max': _f(r['ledger_gap_max']),
            'binding_gate': r['crash_type'],
            'notes': 'Phase1 frozen benchmark (kappa mode); demand baseline only, '
                     'not a Phase2 structural conclusion.',
        }
        for c in EXTRA_COLS:
            row[c] = 'NA'
        rows.append(row)
    return rows


def run_grid():
    rows = []
    # A 路
    rows += run_route_A()

    # B/C 路：终局恒定情景
    for terminal, cal, gA in itertools.product(TERMINALS_STEADY, CALS, GAS):
        res = bm.simulate(cal, gA, order='NA', terminal=terminal,
                          T=T_YEARS)
        notes = ''
        if terminal == 'T_dual':
            notes = 'Phase1 accounting limit; post-tax equity definition -> equity_div=0.'
        rows.append(row_from_result(res, route={'T_tax': 'B', 'T_equity': 'C',
                     'T_mixed': 'C', 'T_dual': 'C'}[terminal],
                     terminal=terminal,
                     scenario=f'steady_{terminal}_{cal}_gA{gA}',
                     policy_order='NA', buyout_year='NA', notes=notes))

    # D 路：买断过渡全网格
    for order, H, prem, thstar, gA, cal, tau_post in itertools.product(
            ORDERS, HORIZONS, PREMIUMS, THETA_STARS, GAS, CALS, TAU_POSTS):
        res = bm.simulate(cal, gA, order=order, terminal='T_buyout',
                          horizon=H, premium=prem, theta_star=thstar,
                          tau_post=tau_post, T=T_YEARS)
        scenario = (f'{order}_H{H}_prem{prem:.2f}_th{thstar}_tauPost{tau_post}'
                    f'_gA{gA}')
        rows.append(row_from_result(res, route='D', terminal='T_buyout',
                                    scenario=scenario, policy_order=order,
                                    buyout_year=H))
    return rows


def write_csv(path, rows, cols):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, 'NA') for c in cols})


def extract_paths(rows):
    """代表路径：base 过渡四制度（失败保留）+ low 可行代表 + 终局对照。"""
    # (scenario, cal, order, terminal, H, prem, gA, theta_star, tau_post, route)
    specs = [
        # base gA=.30 H=10 prem=.15（失败/约束情景，保留非可行路径）
        ('tax-first_H10_prem.15_th1_tauPost0_gA.30', 'base', 'tax-first', 'T_buyout', 10, .15, .30, 1.0, 0.0, 'D'),
        ('buyout-first_H10_prem.15_th1_tauPost0_gA.30', 'base', 'buyout-first', 'T_buyout', 10, .15, .30, 1.0, 0.0, 'D'),
        ('mixed_H10_prem.15_th1_tauPost0_gA.30', 'base', 'mixed', 'T_buyout', 10, .15, .30, 1.0, 0.0, 'D'),
        ('expropriation_H10_prem.15_th1_tauPost0_gA.30', 'base', 'expropriation', 'T_buyout', 10, .15, .30, 1.0, 0.0, 'D'),
        # low 可行代表（viable）
        ('low_expropriation_H1_gA.60_prem0', 'low', 'expropriation', 'T_buyout', 1, .0, .60, 1.0, 0.0, 'D'),
        ('low_buyout-first_H5_gA.60_prem0_tauPost.15', 'low', 'buyout-first', 'T_buyout', 5, .0, .60, 1.0, 0.15, 'D'),
        ('low_mixed_H30_gA.60_prem0', 'low', 'mixed', 'T_buyout', 30, .0, .60, 1.0, 0.0, 'D'),
        ('low_tax-first_H30_gA.10_prem0', 'low', 'tax-first', 'T_buyout', 30, .0, .10, 1.0, 0.0, 'D'),
        # 终局恒定对照
        ('steady_T_tax_base_gA.30', 'base', 'NA', 'T_tax', None, .15, .30, 1.0, 0.0, 'B'),
        ('steady_T_equity_base_gA.30', 'base', 'NA', 'T_equity', None, .15, .30, 1.0, 0.0, 'C'),
        ('steady_T_mixed_base_gA.30', 'base', 'NA', 'T_mixed', None, .15, .30, 1.0, 0.0, 'C'),
    ]
    path_rows = []
    path_cols = ['model', 'scenario', 'route', 'terminal', 'policy_order', 'year',
                 'Y', 'K', 'I', 'C', 'minC', 'debt', 'inflation', 'theta', 'tau',
                 'Omega', 'governance', 'R', 'demand', 'TM', 'F', 'P', 'q',
                 'tax_cap', 'equity_div', 'M']
    for (scenario, cal, order, terminal, H, prem, gA, thstar, tau_post, route) in specs:
        res = bm.simulate(cal, gA, order=order, terminal=terminal,
                          horizon=H if H else 10, premium=prem, theta_star=thstar,
                          tau_post=tau_post, T=T_YEARS)
        for t in range(res['T']):
            path_rows.append({
                'model': MODEL, 'scenario': scenario, 'route': route,
                'terminal': terminal, 'policy_order': order, 'year': t,
                'Y': _f(res['Y'][t]), 'K': _f(res['K'][t]),
                'I': _f(res['I'][t]), 'C': _f(res['C'][t]),
                'minC': _f(res['minC']),
                'debt': _f(res['B'][t] / res['Y'][t]),
                'inflation': _f(res['infl'][t]),
                'theta': _f(res['theta'][t]), 'tau': _f(res['tau'][t]),
                'Omega': _f(res['Omega'][t]),
                'governance': _f(res['G'][t] / res['Y'][t]),
                'R': _f(res['R'][t]), 'demand': _f(res['demand'][t]),
                'TM': _f(res['TM'][t]), 'F': _f(res['F'][t]),
                'P': _f(res['P'][t]), 'q': _f(res['q'][t]),
                'tax_cap': _f(res['tax_cap'][t]),
                'equity_div': _f(res['equity_div'][t]),
                'M': _f(res['M'][t]),
            })
    return path_cols, path_rows


def make_figs(rows):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams['font.size'] = 9

    # ---- Fig 1: 四制度路径对照（base, gA=.30, H=10, prem=.15, θ*=1）----
    fig, ax = plt.subplots(2, 2, figsize=(11, 7))
    orders = ['tax-first', 'buyout-first', 'mixed', 'expropriation']
    colors = {'tax-first': '#1f77b4', 'buyout-first': '#d62728',
              'mixed': '#2ca02c', 'expropriation': '#7f7f7f'}
    res_by = {}
    for o in orders:
        res_by[o] = bm.simulate('base', 0.30, order=o, terminal='T_buyout',
                                horizon=10, premium=0.15, theta_star=1.0,
                                tau_post=0.0, T=T_YEARS)
    for o in orders:
        r = res_by[o]
        t = np.arange(r['T'])
        ax[0, 0].plot(t, r['theta'], color=colors[o], label=o)
        ax[0, 1].plot(t, r['B'] / r['Y'], color=colors[o], label=o)
        ax[1, 0].plot(t, r['R'] / r['Y'], color=colors[o], label=o)
        ax[1, 1].plot(t, r['C'], color=colors[o], label=o)
    ax[0, 0].set_title('Public equity share θ_t'); ax[0, 0].set_ylabel('θ')
    ax[0, 1].set_title('Debt / GDP'); ax[0, 1].set_ylabel('B/Y')
    ax[1, 0].set_title('Public claim R / GDP'); ax[1, 0].set_ylabel('R/Y')
    ax[1, 1].set_title('Consumption C_t (floor=0.30)'); ax[1, 1].set_ylabel('C')
    ax[1, 1].axhline(0.30, ls='--', color='k', lw=0.8)
    for a in ax.flat:
        a.set_xlabel('year'); a.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig1_paths_compare.png'), dpi=140)
    plt.close(fig)

    # ---- Fig 2: 债务峰值 / 消费谷底 vs 买断年限 H（low 校准；base/high 全部触债务陷阱）----
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    Hs = HORIZONS
    for o in orders:
        peaks, troughs = [], []
        for H in Hs:
            r = bm.simulate('low', 0.30, order=o, terminal='T_buyout',
                            horizon=H, premium=0.15, theta_star=1.0,
                            tau_post=0.0, T=T_YEARS)
            peaks.append(r['debt_peak']); troughs.append(r['minC'])
        ax[0].plot(Hs, peaks, marker='o', color=colors[o], label=o)
        ax[1].plot(Hs, troughs, marker='o', color=colors[o], label=o)
    ax[0].set_title('Low friction: debt peak / GDP vs horizon')
    ax[0].set_xlabel('H (years)')
    ax[0].set_ylabel('max B/Y'); ax[0].legend(fontsize=7)
    ax[1].set_title('Low friction: consumption trough vs horizon')
    ax[1].set_xlabel('H (years)')
    ax[1].set_ylabel('min C'); ax[1].axhline(0.30, ls='--', color='k', lw=0.8)
    ax[1].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig2_horizon_tradeoff.png'), dpi=140)
    plt.close(fig)

    # ---- Fig 3: 溢价 × 校准 债务峰值热力图（tax-first, gA=.30, H=10, θ*=1）----
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    prem_grid = np.array(PREMIUMS); cal_grid = np.array(CALS)
    for j, metric in enumerate(['debt_peak', 'minC']):
        M = np.zeros((len(cal_grid), len(prem_grid)))
        for i, cal in enumerate(cal_grid):
            for k, prem in enumerate(prem_grid):
                r = bm.simulate(cal, 0.30, order='tax-first', terminal='T_buyout',
                                horizon=10, premium=prem, theta_star=1.0,
                                tau_post=0.0, T=T_YEARS)
                M[i, k] = r[metric]
        im = ax[j].imshow(M, aspect='auto', cmap='viridis')
        ax[j].set_xticks(range(len(prem_grid))); ax[j].set_xticklabels([f'{p:.2f}' for p in prem_grid])
        ax[j].set_yticks(range(len(cal_grid))); ax[j].set_yticklabels(cal_grid)
        ax[j].set_xlabel('premium'); ax[j].set_title(f'tax-first: {metric}')
        for i in range(len(cal_grid)):
            for k in range(len(prem_grid)):
                ax[j].text(k, i, f'{M[i,k]:.2f}', ha='center', va='center',
                           color='white', fontsize=8)
        fig.colorbar(im, ax=ax[j])
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig3_premium_calibration_heatmap.png'), dpi=140)
    plt.close(fig)

    # ---- Fig 4: A/B/C/D 终局对照（base, gA=.30）----
    fig, ax = plt.subplots(1, 4, figsize=(13, 4))
    bench = {
        'A\nP1-kappa': None,
        'B\nT_tax': bm.simulate('base', 0.30, 'NA', 'T_tax', T=T_YEARS),
        'C\nT_equity': bm.simulate('base', 0.30, 'NA', 'T_equity', T=T_YEARS),
        'C\nT_mixed': bm.simulate('base', 0.30, 'NA', 'T_mixed', T=T_YEARS),
        'D\nbuyout': res_by['tax-first'],
    }
    # A 路数值取自 Phase1 冻结基准
    import china_macro_model_p5 as p1
    pa = p1.ChinaParams(financing_mode='kappa', approp_rate=0.5, tau_K=0.15,
                        theta=0.0, mu_TM=0.50, gA=0.30, transfer_design='existing')
    ra = p1.simulate_china(pa)
    bench['A\nP1-kappa'] = dict(A=ra['A_t_arr'][-1]/ra['GDP'][-1],
                                q=ra['tax_capture'][-1], debt=ra['debt_ratio_end'],
                                minC=ra['minC'])
    labels = list(bench.keys())
    series = {'A_end/GDP': [], 'q_eff': [], 'debt_peak': [], 'minC': []}
    for lab in labels:
        b = bench[lab]
        if lab.startswith('A'):
            series['A_end/GDP'].append(b['A']); series['q_eff'].append(b['q'])
            series['debt_peak'].append(b['debt']); series['minC'].append(b['minC'])
        else:
            series['A_end/GDP'].append(b['A_end_over_GDP'])
            series['q_eff'].append(b['q_effective'])
            series['debt_peak'].append(b['debt_peak']); series['minC'].append(b['minC'])
    titles = ['A_end/GDP', 'q_effective', 'debt peak/GDP', 'min C (floor .30)']
    keys = ['A_end/GDP', 'q_eff', 'debt_peak', 'minC']
    for j, a in enumerate(ax):
        vals = series[keys[j]]
        a.bar(range(len(labels)), vals, color='#4c78a8')
        a.set_xticks(range(len(labels))); a.set_xticklabels(labels, fontsize=7)
        a.set_title(titles[j])
        if keys[j] == 'minC':
            a.axhline(0.30, ls='--', color='r', lw=0.8)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig4_route_terminal_compare.png'), dpi=140)
    plt.close(fig)


def write_params():
    params = dict(
        agent=AGENT_ID, model=MODEL, T_years=T_YEARS,
        accounting='post-tax equity: tax_cap=τ·q·π; equity_div=θ·(1−τ)·q·π; '
                   'q=q_admin·q_reloc·q_gov carries governance loss; no double claim',
        calibrations=bm.CALIBRATIONS,
        order_split=bm.ORDER_SPLIT,
        grid=dict(orders=ORDERS, horizons=HORIZONS, premiums=PREMIUMS,
                  theta_stars=THETA_STARS, gA=GAS, calibrations=CALS,
                  tau_posts=TAU_POSTS, terminals_steady=TERMINALS_STEADY),
        constants=dict(Cmin=0.30, K0=3.0, Y0=1.0, N=1.0, LS=1.0, w=1.0,
                       debt_trap_guard=50.0, infl_cap=0.15),
        notes='All friction parameters are scenario settings, not empirical estimates; '
              'calibration ranges follow spec §3.1. No tuning to force θ=1.'
    )
    with open(os.path.join(AGENT, 'params.json'), 'w', encoding='utf-8') as f:
        json.dump(params, f, ensure_ascii=False, indent=2)


def main():
    log('=== P5 Phase2 Agent2 buyout model: grid run ===')
    rows = run_grid()
    log(f'total rows: {len(rows)}')

    write_csv(os.path.join(OUT, 'zoo_rows.csv'), rows, ZOO_COLS)
    write_csv(os.path.join(OUT, 'model_grid.csv'), rows, GRID_COLS)

    path_cols, path_rows = extract_paths(rows)
    write_csv(os.path.join(OUT, 'paths.csv'), path_rows, path_cols)

    # failures: 非 viable 或非成功，含角点/非单调
    fail_rows = [r for r in rows if not (r['viable'] and r['phase2_success'])]
    write_csv(os.path.join(OUT, 'failures.csv'), fail_rows, GRID_COLS)
    log(f'failures/non-viable rows: {len(fail_rows)}')

    make_figs(rows)
    write_params()

    # 统计摘要
    viable = sum(1 for r in rows if r['viable'])
    succ = sum(1 for r in rows if r['phase2_success'])
    ledger = [float(r['ledger_gap_max']) for r in rows
              if r['ledger_gap_max'] not in ('NA', '')]
    log(f'viable={viable}  phase2_success={succ}  '
        f'max ledger_gap={max(ledger):.3e}')

    with open(os.path.join(LOG, 'run.log'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(log_lines))

    # SHA256SUMS（交付物清单）
    deliverables = ['outputs/zoo_rows.csv', 'outputs/model_grid.csv',
                    'outputs/paths.csv', 'outputs/failures.csv',
                    'params.json', 'report.md']
    for fn in sorted(os.listdir(FIG)):
        deliverables.append(os.path.join('figs', fn))
    hashes = []
    for rel in deliverables:
        p = os.path.join(AGENT, rel)
        if os.path.exists(p):
            h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
            hashes.append(f'{h}  {rel}')
    with open(os.path.join(AGENT, 'SHA256SUMS.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(hashes) + '\n')
    log('DONE')


if __name__ == '__main__':
    main()

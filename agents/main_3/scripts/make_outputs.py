# -*- coding: utf-8 -*-
"""
P5 main_3 — 汇总 frontier/failure 摘要、出图、写 params.json / report.md。
读取 outputs/*_grid.csv（run_grid.py 产物），不读取其他 Agent 输出。
"""
import os
import csv
import json
import math
import time
import hashlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
OUT_DIR = os.path.join(BASE, 'outputs')
FIG_DIR = os.path.join(BASE, 'figs')
LOG_DIR = os.path.join(BASE, 'logs')
ENGINE = os.path.join(BASE, 'engine', 'china_macro_model_p5.py')
os.makedirs(FIG_DIR, exist_ok=True)

GATE_COLORS = {
    'none': '#2ca02c', 'omega': '#d62728', 'econ': '#ff7f0e',
    'debt': '#9467bd', 'social': '#8c564b', 'crash': '#000000',
    'ledger': '#7f7f7f',
}
GATE_ORDER = ['none', 'omega', 'econ', 'debt', 'social', 'ledger', 'crash']


def fnum(x):
    if x in ('', 'NA', None):
        return float('nan')
    try:
        v = float(x)
        return v
    except ValueError:
        return float('nan')


def load(route):
    rows = list(csv.DictReader(open(os.path.join(OUT_DIR, f'{route}_grid.csv'),
                                    encoding='utf-8')))
    for r in rows:
        for k in ('gA', 'tau_K', 'theta', 'kappa', 'mu_TM', 'phi_max',
                  'Omega_min', 'minC', 'ledger_gap_max', 'A_end_over_GDP',
                  'B_end_over_GDP', 'debt_ratio_max', 'h_debt_ratio_max',
                  'stress_peak', 'Urem_end'):
            r[k] = fnum(r[k])
        r['phase2_success'] = r['phase2_success'] == 'True'
        r['debt_crash'] = r['debt_crash'] == 'True'
        r['social_crash'] = r['social_crash'] == 'True'
        r['ledger_ok'] = r['ledger_ok'] == 'True'
    return rows


def feasible(rows):
    return [r for r in rows if r['phase2_success']]


def frontier(rows, policy_key):
    """按 (design,gA,mu) 求可行最小政策值；返回 dict 行列表。"""
    groups = defaultdict(list)
    for r in rows:
        groups[(r['transfer_design'], round(r['gA'], 6), r['mu_TM'])].append(r)
    out = []
    for (design, gA, mu), rs in sorted(groups.items()):
        ok = feasible(rs)
        if ok:
            star = min(ok, key=lambda r: r[policy_key])
            out.append(dict(design=design, gA=gA, mu_TM=mu,
                            star=star[policy_key], n_pass=len(ok), n_total=len(rs),
                            Omega_min=star['Omega_min'], minC=star['minC'],
                            A_Y=star['A_end_over_GDP'], B_Y=star['B_end_over_GDP'],
                            note=''))
        else:
            out.append(dict(design=design, gA=gA, mu_TM=mu, star=float('nan'),
                            n_pass=0, n_total=len(rs), Omega_min=float('nan'),
                            minC=float('nan'), A_Y=float('nan'),
                            B_Y=float('nan'), note='no feasible point on grid'))
    return out


def main():
    A = load('A'); B = load('B'); C = load('C')
    all_rows = {'A': A, 'B': B, 'C': C}

    # ---------- 1. frontier_summary.csv ----------
    frows = []
    fa = frontier(A, 'kappa')
    for r in fa:
        frows.append(dict(agent='main_3', route='A', design=r['design'],
                           gA=r['gA'], mu_TM=r['mu_TM'], kappa_star=r['star'],
                           tau_star=float('nan'), theta_star=float('nan'),
                           pass_n=r['n_pass'], total_n=r['n_total'],
                           Omega_min=r['Omega_min'], minC=r['minC'],
                           A_end_over_GDP=r['A_Y'], B_end_over_GDP=r['B_Y'],
                           note=r['note']))
    fb = frontier(B, 'tau_K')
    for r in fb:
        frows.append(dict(agent='main_3', route='B', design=r['design'],
                           gA=r['gA'], mu_TM=r['mu_TM'], kappa_star=float('nan'),
                           tau_star=r['star'], theta_star=float('nan'),
                           pass_n=r['n_pass'], total_n=r['n_total'],
                           Omega_min=r['Omega_min'], minC=r['minC'],
                           A_end_over_GDP=r['A_Y'], B_end_over_GDP=r['B_Y'],
                           note=r['note']))
    # C: 二维前沿 —— 每个 (design,gA,mu) 记录可行最小 tau 与最小 theta
    groups = defaultdict(list)
    for r in C:
        groups[(r['transfer_design'], round(r['gA'], 6), r['mu_TM'])].append(r)
    for (design, gA, mu), rs in sorted(groups.items()):
        ok = feasible(rs)
        if ok:
            tau_star = min(r['tau_K'] for r in ok)
            theta_star = min(r['theta'] for r in ok)
            rep = min(ok, key=lambda r: r['tau_K'] + r['theta'])
            note = f'feasible pairs={len(ok)}; min(tau,theta)=({tau_star},{theta_star})'
            frows.append(dict(agent='main_3', route='C', design=design, gA=gA,
                               mu_TM=mu, kappa_star=float('nan'),
                               tau_star=tau_star, theta_star=theta_star,
                               pass_n=len(ok), total_n=len(rs),
                               Omega_min=rep['Omega_min'], minC=rep['minC'],
                               A_end_over_GDP=rep['A_end_over_GDP'],
                               B_end_over_GDP=rep['B_end_over_GDP'], note=note))
        else:
            frows.append(dict(agent='main_3', route='C', design=design, gA=gA,
                               mu_TM=mu, kappa_star=float('nan'),
                               tau_star=float('nan'), theta_star=float('nan'),
                               pass_n=0, total_n=len(rs), Omega_min=float('nan'),
                               minC=float('nan'), A_end_over_GDP=float('nan'),
                               B_end_over_GDP=float('nan'),
                               note='no feasible point on grid'))

    # C 角点结果单列（spec 要求报告；existing 与 universal 均纳入）
    corners = [(1.0, 1.0), (1.0, 0.0), (0.0, 1.0), (0.15, 1.0)]
    corner_rows = []
    for ct in corners:
        for r in C:
            if (abs(r['tau_K'] - ct[0]) < 1e-9 and abs(r['theta'] - ct[1]) < 1e-9
                    and r['mu_TM'] == 0.5):
                corner_rows.append(dict(
                    agent='main_3', route='C', design=r['transfer_design'],
                    gA=r['gA'], mu_TM=0.5, kappa_star=float('nan'),
                    tau_star=ct[0], theta_star=ct[1],
                    pass_n=int(r['phase2_success']), total_n=1,
                    Omega_min=r['Omega_min'], minC=r['minC'],
                    A_end_over_GDP=r['A_end_over_GDP'], B_end_over_GDP=r['B_end_over_GDP'],
                    note=f'corner (tau,theta)=({ct[0]},{ct[1]})'))

    fcols = ['agent', 'route', 'design', 'gA', 'mu_TM', 'kappa_star',
             'tau_star', 'theta_star', 'pass_n', 'total_n', 'Omega_min',
             'minC', 'A_end_over_GDP', 'B_end_over_GDP', 'note']
    with open(os.path.join(OUT_DIR, 'frontier_summary.csv'), 'w', newline='',
              encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fcols)
        w.writeheader()
        for r in frows + corner_rows:
            w.writerow(r)

    # ---------- 2. 统计量（供报告与图） ----------
    stats = {}
    for route, rows in all_rows.items():
        n = len(rows)
        n_pass = sum(r['phase2_success'] for r in rows)
        gates = Counter(r['binding_gate'] for r in rows)
        led = [r['ledger_gap_max'] for r in rows if not math.isnan(r['ledger_gap_max'])]
        br = [r['debt_ratio_max'] for r in rows if not math.isnan(r['debt_ratio_max'])]
        hr = [r['h_debt_ratio_max'] for r in rows if not math.isnan(r['h_debt_ratio_max'])]
        stats[route] = dict(
            n=n, n_pass=n_pass, n_fail=n - n_pass,
            gates=dict(gates), ledger_max=max(led) if led else float('nan'),
            debt_B_max=max(br) if br else float('nan'),
            debt_H_max=max(hr) if hr else float('nan'),
            n_debt_crash=sum(r['debt_crash'] for r in rows),
            n_social_crash=sum(r['social_crash'] for r in rows),
        )

    # B 100% 税极限
    B_t1 = [r for r in B if r['tau_K'] == 1.0]
    B_t1_pass = [r for r in B_t1 if r['phase2_success']]
    def qstat(rs, k):
        v = [r[k] for r in rs if not math.isnan(r[k])]
        if not v:
            return (float('nan'), float('nan'), float('nan'))
        return (min(v), float(np.median(v)), max(v))
    B_t1_stat = dict(
        n=len(B_t1), n_pass=len(B_t1_pass),
        gates=dict(Counter(r['binding_gate'] for r in B_t1)),
        Omega=qstat(B_t1, 'Omega_min'), minC=qstat(B_t1, 'minC'),
        A_Y=qstat(B_t1, 'A_end_over_GDP'))

    # ---------- 3. 图 ----------
    gA_core = [0.10, 0.145, 0.30, 0.60, 1.00, 1.50]
    mu_show = [0.30, 0.50, 0.80]

    # Fig 1: 前沿曲线 + C 二维可行域
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
    ax = axes[0]
    for design, ls in [('existing', '-'), ('universal', '--')]:
        for mu in mu_show:
            xs, ys = [], []
            for gA in gA_core:
                hit = [r for r in fa if r['design'] == design and
                       abs(r['gA'] - gA) < 1e-9 and r['mu_TM'] == mu]
                if hit and not math.isnan(hit[0]['star']):
                    xs.append(gA); ys.append(hit[0]['star'])
            if xs:
                ax.plot(xs, ys, ls, marker='o', label=f'{design} μ={mu}')
    ax.set_title('A: κ*(gA) exogenous-claim frontier')
    ax.set_xlabel('gA'); ax.set_ylabel('κ*'); ax.legend(fontsize=7); ax.grid(alpha=.3)

    ax = axes[1]
    for design, ls in [('existing', '-'), ('universal', '--')]:
        for mu in mu_show:
            xs, ys = [], []
            for gA in gA_core:
                hit = [r for r in fb if r['design'] == design and
                       abs(r['gA'] - gA) < 1e-9 and r['mu_TM'] == mu]
                if hit and not math.isnan(hit[0]['star']):
                    xs.append(gA); ys.append(hit[0]['star'])
            if xs:
                ax.plot(xs, ys, ls, marker='o', label=f'{design} μ={mu}')
    ax.set_title('B: τ^K*(gA) capital-tax frontier')
    ax.set_xlabel('gA'); ax.set_ylabel('τ^K*'); ax.legend(fontsize=7); ax.grid(alpha=.3)

    ax = axes[2]
    gA_sel = 0.60
    sub = [r for r in C if r['transfer_design'] == 'existing' and
           r['mu_TM'] == 0.5 and abs(r['gA'] - gA_sel) < 1e-9]
    taus = sorted({r['tau_K'] for r in sub})
    thetas = sorted({r['theta'] for r in sub})
    M = np.full((len(thetas), len(taus)), np.nan)
    for r in sub:
        i = thetas.index(r['theta']); j = taus.index(r['tau_K'])
        M[i, j] = 1.0 if r['phase2_success'] else 0.0
    ax.imshow(M, origin='lower', aspect='auto', cmap='RdYlGn', vmin=0, vmax=1,
              extent=[-0.5, len(taus) - 0.5, -0.5, len(thetas) - 0.5])
    ax.set_xticks(range(len(taus))); ax.set_xticklabels([f'{t:.2g}' for t in taus],
                                                        rotation=45, fontsize=7)
    ax.set_yticks(range(len(thetas))); ax.set_yticklabels([f'{th:.2g}' for th in thetas])
    ax.set_xlabel('τ^K'); ax.set_ylabel('θ')
    ax.set_title(f'C: feasible (τ,θ) grid, gA={gA_sel}')
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, 'frontier_curves.png'), dpi=150)
    plt.close(fig)

    # Fig 2: 失败门热力图（A/B/C）
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8))

    def gate_heat(ax, rows, xkey, xvals, title, design='existing', mu=0.5,
                  tau_fix=None):
        sub = [r for r in rows if r['transfer_design'] == design and r['mu_TM'] == mu]
        if tau_fix is not None:
            sub = [r for r in sub if abs(r['tau_K'] - tau_fix) < 1e-9]
        yvals = gA_core
        M = np.full((len(yvals), len(xvals)), '', dtype=object)
        for r in sub:
            if r['gA'] in yvals and r[xkey] in xvals:
                i = yvals.index(r['gA']); j = xvals.index(r[xkey])
                M[i, j] = r['binding_gate']
        # 颜色编码
        Cmat = np.zeros((len(yvals), len(xvals), 3))
        for i in range(len(yvals)):
            for j in range(len(xvals)):
                g = M[i, j] if M[i, j] else 'NA'
                Cmat[i, j] = matplotlib.colors.to_rgb(
                    '#dddddd' if g == 'NA' else GATE_COLORS.get(g, '#000000'))
        ax.imshow(Cmat, origin='lower', aspect='auto',
                  extent=[-0.5, len(xvals) - 0.5, -0.5, len(yvals) - 0.5])
        ax.set_xticks(range(len(xvals)))
        ax.set_xticklabels([f'{v:.2g}' for v in xvals], rotation=45, fontsize=7)
        ax.set_yticks(range(len(yvals))); ax.set_yticklabels([f'{v:g}' for v in yvals])
        ax.set_xlabel(xkey); ax.set_ylabel('gA'); ax.set_title(title)
        for i in range(len(yvals)):
            for j in range(len(xvals)):
                g = M[i, j] if M[i, j] else 'NA'
                ax.text(j, i, g[:4], ha='center', va='center', fontsize=6,
                        color='white' if g in ('omega', 'debt', 'crash', 'social') else 'black')

    gate_heat(axes[0], A, 'kappa', [0.0, 0.25, 0.50, 0.75, 1.0],
              'A gate map (existing, μ=0.5)')
    gate_heat(axes[1], B, 'tau_K', [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
              'B gate map (existing, μ=0.5)')
    gate_heat(axes[2], C, 'theta', [0.0, 0.15, 0.30, 0.50, 0.75, 1.0],
              'C gate map (existing, τ=0.5, μ=0.5)', tau_fix=0.5)
    # 图例
    handles = [plt.Rectangle((0, 0), 1, 1, color=GATE_COLORS[g]) for g in GATE_ORDER]
    fig.legend(handles, GATE_ORDER, loc='lower center', ncol=7, fontsize=8)
    fig.tight_layout(rect=[0, 0.08, 1, 1])
    fig.savefig(os.path.join(FIG_DIR, 'failure_gate_map.png'), dpi=150)
    plt.close(fig)

    # Fig 3: Omega_min 热力图（B: gA×tau；C: tau×theta at gA=0.60）
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    ax = axes[0]
    sub = [r for r in B if r['transfer_design'] == 'existing' and r['mu_TM'] == 0.5]
    taus = sorted({r['tau_K'] for r in sub})
    M = np.full((len(gA_core), len(taus)), np.nan)
    for r in sub:
        i = gA_core.index(r['gA']); j = taus.index(r['tau_K'])
        M[i, j] = r['Omega_min']
    im = ax.imshow(M, origin='lower', aspect='auto', cmap='viridis')
    ax.set_xticks(range(len(taus))); ax.set_xticklabels([f'{t:.2g}' for t in taus],
                                                        rotation=45, fontsize=7)
    ax.set_yticks(range(len(gA_core))); ax.set_yticklabels([f'{v:g}' for v in gA_core])
    ax.set_xlabel('τ^K'); ax.set_ylabel('gA'); ax.set_title('B: Ω_min (existing, μ=0.5)')
    fig.colorbar(im, ax=ax)
    ax = axes[1]
    sub = [r for r in C if r['transfer_design'] == 'existing' and r['mu_TM'] == 0.5
           and abs(r['gA'] - 0.60) < 1e-9]
    taus = sorted({r['tau_K'] for r in sub})
    thetas = sorted({r['theta'] for r in sub})
    M = np.full((len(thetas), len(taus)), np.nan)
    for r in sub:
        i = thetas.index(r['theta']); j = taus.index(r['tau_K'])
        M[i, j] = r['Omega_min']
    im = ax.imshow(M, origin='lower', aspect='auto', cmap='viridis')
    ax.set_xticks(range(len(taus))); ax.set_xticklabels([f'{t:.2g}' for t in taus],
                                                        rotation=45, fontsize=7)
    ax.set_yticks(range(len(thetas))); ax.set_yticklabels([f'{th:.2g}' for th in thetas])
    ax.set_xlabel('τ^K'); ax.set_ylabel('θ'); ax.set_title('C: Ω_min, gA=0.60')
    fig.colorbar(im, ax=ax)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, 'omega_min_heatmap.png'), dpi=150)
    plt.close(fig)

    # Fig 4: 消费地板与索取上限（B: minC / A-Y 随 τ；分 gA）
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    ax = axes[0]
    for gA in [0.145, 0.30, 0.60, 1.00]:
        sub = [r for r in B if r['transfer_design'] == 'existing' and r['mu_TM'] == 0.5
               and abs(r['phi_max'] - 0.65) < 1e-9 and abs(r['gA'] - gA) < 1e-9]
        sub.sort(key=lambda r: r['tau_K'])
        ax.plot([r['tau_K'] for r in sub], [r['minC'] for r in sub],
                marker='o', ms=3, label=f'gA={gA}')
    ax.axhline(0.30, color='k', ls='--', lw=1, label='Cmin=0.30')
    ax.set_xlabel('τ^K'); ax.set_ylabel('min C'); ax.set_title('B: minC vs capital tax (φ=0.65)')
    ax.legend(fontsize=7); ax.grid(alpha=.3)
    ax = axes[1]
    for gA in [0.145, 0.30, 0.60, 1.00]:
        sub = [r for r in B if r['transfer_design'] == 'existing' and r['mu_TM'] == 0.5
               and abs(r['phi_max'] - 0.65) < 1e-9 and abs(r['gA'] - gA) < 1e-9]
        sub.sort(key=lambda r: r['tau_K'])
        ax.plot([r['tau_K'] for r in sub], [r['A_end_over_GDP'] for r in sub],
                marker='o', ms=3, label=f'gA={gA}')
    ax.axhline(1.0, color='k', ls='--', lw=1, label='A/Y=1 ceiling')
    ax.set_xlabel('τ^K'); ax.set_ylabel('A_end / GDP'); ax.set_title('B: public claim over GDP (φ=0.65)')
    ax.legend(fontsize=7); ax.grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, 'consumption_claim.png'), dpi=150)
    plt.close(fig)

    # ---------- 4. params.json ----------
    engine_hash = hashlib.sha256(open(ENGINE, 'rb').read()).hexdigest()
    params = dict(
        agent='main_3',
        scope='P5 A/B/C first-round full grid (independent run)',
        model_spec_version='P5 base v0.1 (2026-12-22)',
        engine=dict(path='agents/main_3/engine/china_macro_model_p5.py',
                    sha256=engine_hash),
        fixed=dict(chi_endog=False, sCap=0.0, trans_share=1.0,
                   ration_finance=True, T=80, eta=0.40, eta_theta=0.0,
                   gov_loss=0.0, flight_tau=0.0, flight_theta=0.0,
                   tax_capture_erosion=0.0, tax_replacement=0.0,
                   transfer_leakage=0.0, coverage_omit=0.0, theta_max=1.0,
                   dCap=0.73, B_gov0=0.685, land0=0.036, ai_levy=0.0),
        grids=dict(
            gA_core=gA_core, mu_core=[0.30, 0.50, 0.80],
            phi_max_core=[0.50, 0.65, 0.80],
            tau_core=[0.0, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70,
                      0.80, 0.90, 1.0],
            theta_core=[0.0, 0.15, 0.30, 0.50, 0.75, 1.0],
            kappa_grid=[0.0, 0.25, 0.50, 0.75, 1.0],
            univ_rates=[0.2, 0.3, 0.4]),
        counts={k: v['n'] for k, v in stats.items()},
        pass_counts={k: v['n_pass'] for k, v in stats.items()},
        ledger=dict(ledger_gap_max_per_route={k: v['ledger_max'] for k, v in stats.items()},
                    debt_B_gdp_max={k: v['debt_B_max'] for k, v in stats.items()},
                    debt_H_gdp_max={k: v['debt_H_max'] for k, v in stats.items()},
                    dCap=0.73, hCap=0.05),
        b_tau1_limit=dict(n=B_t1_stat['n'], n_pass=B_t1_stat['n_pass'],
                          gates=B_t1_stat['gates'], Omega=B_t1_stat['Omega'],
                          minC=B_t1_stat['minC'], A_Y=B_t1_stat['A_Y']),
    )
    with open(os.path.join(BASE, 'params.json'), 'w', encoding='utf-8') as f:
        json.dump(params, f, ensure_ascii=False, indent=2)

    # 把统计量落盘供报告脚本使用
    summary = dict(stats=stats, B_t1=B_t1_stat,
                   frontier=dict(A=fa, B=fb, C=[dict(
                       design=k[0], gA=k[1], mu_TM=k[2], n_pass=len(feasible(rs)),
                       n_total=len(rs)) for k, rs in groups.items()]))
    with open(os.path.join(OUT_DIR, '_stats.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2, default=str)

    # 追加审计日志
    with open(os.path.join(LOG_DIR, 'run.log'), 'a', encoding='utf-8') as lf:
        lf.write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] make_outputs: '
                 f'{ {k: dict(n=v["n"], n_pass=v["n_pass"], gates=v["gates"]) for k, v in stats.items()} }\n')
        lf.write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] ledger max per route: '
                 f'{ {k: v["ledger_max"] for k, v in stats.items()} }; '
                 f'B/Y max: { {k: round(v["debt_B_max"], 4) for k, v in stats.items()} }; '
                 f'H/Y max: { {k: round(v["debt_H_max"], 4) for k, v in stats.items()} }\n')

    print('outputs written:', os.listdir(OUT_DIR))
    print('figs:', os.listdir(FIG_DIR))
    print('stats:', json.dumps({k: dict(n=v['n'], n_pass=v['n_pass'],
                                      gates=v['gates']) for k, v in stats.items()},
                              ensure_ascii=False))


if __name__ == '__main__':
    main()

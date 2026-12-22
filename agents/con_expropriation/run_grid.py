# -*- coding: utf-8 -*-
"""
P5 约束 Agent：征用/产权/行政摩擦扫描（con_expropriation）
=============================================================
在 A(kappa)/B(tax)/C(equity) 三路分别叠加：
  * theta_max  : 公共股权硬上限（征用/产权保护摩擦）
  * gov_loss   : 国有股权治理/行政效率损失（作用于 equity_div）
  * eta_theta  : 公共股权对增长的额外抑制
对照：理想上界（theta_max=1, gov_loss=0, eta_theta=0）与加约束真实区间。
只读共享规范/引擎/P4 快照；不改 P4/P3/共享根/其他 Agent 目录。
"""
import os, sys, json, hashlib, itertools, datetime, logging
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BASE = os.path.dirname(os.path.abspath(__file__))
ENG = os.path.join(BASE, 'engine')
sys.path.insert(0, ENG)
import importlib.util
_spec = importlib.util.spec_from_file_location('p5', os.path.join(ENG, 'china_macro_model_p5.py'))
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)

OUT = os.path.join(BASE, 'outputs')
FIG = os.path.join(BASE, 'figs')
LOGD = os.path.join(BASE, 'logs')
for d in (OUT, FIG, LOGD):
    os.makedirs(d, exist_ok=True)

# ---------- 日志 ----------
log_path = os.path.join(LOGD, 'run.log')
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s %(levelname)s %(message)s',
                    handlers=[logging.FileHandler(log_path, mode='w', encoding='utf-8'),
                              logging.StreamHandler(sys.stdout)])
log = logging.getLogger('con_expropriation')

# ---------- P5 基准参数（shared/p5_core_grids.md：chi_endog=False, sCap=0,
# trans_share=1, ration_finance=True, T=80；其余沿用引擎默认） ----------
BASE_KW = dict(
    chi_endog=False, sCap=0.0, trans_share=1.0, ration_finance=True, T=80,
    flight_tau=0.0, flight_theta=0.0, tax_capture_erosion=0.0, ai_levy=0.0,
    eta=0.40, phi_max=0.65, phi_base=0.15, resp=0.50,
    transfer_design='existing', univ_rate=0.30,
    transfer_leakage=0.0, coverage_omit=0.0,
)

# ---------- 摩擦扫描网格 ----------
THETA_MAX_GRID = [1.00, 0.75, 0.50, 0.25]
GOV_LOSS_GRID = [0.00, 0.10, 0.25, 0.40]
ETA_THETA_GRID = [0.00, 0.10, 0.20, 0.30]

# 复合情景（理想 / 轻度 / 中度 / 重度）
SCENARIOS = {
    'ideal':    dict(theta_max=1.00, gov_loss=0.00, eta_theta=0.00),
    'mild':     dict(theta_max=0.75, gov_loss=0.10, eta_theta=0.10),
    'moderate': dict(theta_max=0.50, gov_loss=0.25, eta_theta=0.20),
    'severe':   dict(theta_max=0.25, gov_loss=0.40, eta_theta=0.30),
}

# ---------- 路线网格 ----------
G_A = [0.145, 0.30, 0.60, 1.00, 1.50]
KAPPAS = [0.0, 0.50, 1.00]
MUS = [0.30, 0.50, 0.80]
TAU_B = [0.0, 0.25, 0.50, 0.75, 1.00]
TAU_C = [0.0, 0.15, 0.50, 0.75, 1.00]
THETA_C = [0.0, 0.15, 0.50, 0.75, 1.00]


def binding_gate(r):
    if r['omega_min'] < 1.0:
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


def failure_class(route, gate, truncated, gov_loss, eta_theta):
    if gate == 'omega':
        # A/B 路摩擦未激活（kappa 外生；tax 路 theta_use=0），Ω 失败一律归财政缺口
        if route == 'C':
            if truncated:
                return 'expropriation_cap'
            if gov_loss > 0.0:
                return 'governance_loss'
            if eta_theta > 0.0:
                return 'growth_suppression'
        return 'fiscal_gap'
    return {'econ': 'consumption_floor', 'debt': 'debt_ceiling',
            'social': 'social_stress', 'ledger': 'ledger', 'none': 'none'}[gate]


def run_one(route, gA, tau_K, theta, kappa, mu, scenario,
            theta_max, gov_loss, eta_theta, sens_label=''):
    kw = dict(BASE_KW)
    kw.update(gA=gA, mu_TM=mu, tau_K=tau_K, theta=theta,
              theta_max=theta_max, gov_loss=gov_loss, eta_theta=eta_theta)
    if route == 'A':
        kw['financing_mode'] = 'kappa'
        kw['approp_rate'] = kappa
    elif route == 'B':
        kw['financing_mode'] = 'tax'
        kw['theta'] = 0.0
    else:
        kw['financing_mode'] = 'equity'
    p = m.ChinaParams(**kw)
    r = m.simulate_china(p)

    truncated = bool(theta > theta_max + 1e-12)
    gate = binding_gate(r)
    fclass = failure_class(route, gate, truncated, gov_loss, eta_theta)
    friction_active = bool(truncated or gov_loss > 0.0 or eta_theta > 0.0)

    gdp_end = float(r['GDP'][-1])
    rec = dict(
        agent='con_expropriation', route=route, financing_mode=r['financing_mode'],
        scenario=scenario, sens_label=sens_label,
        gA=gA, tau_K=float(r['tau_K']), theta=theta, theta_eff=float(r['theta']),
        theta_requested=theta, theta_truncated=truncated,
        kappa=kappa, mu_TM=mu, phi_max=0.65, phi_base=0.15, resp=0.50,
        transfer_design='existing', univ_rate=0.30,
        transfer_leakage=0.0, coverage_omit=0.0,
        flight_tau=0.0, flight_theta=0.0, tax_capture_erosion=0.0, eta=0.40,
        eta_theta=eta_theta, theta_max=theta_max, gov_loss=gov_loss,
        dCap=0.73, B_gov0=0.685, land0=0.036, transition_years=0,
        phase2_success=bool(r['phase2_success']),
        Omega_min=float(r['omega_min']), minC=float(r['minC']),
        binding_gate=gate, failure_class=fclass, friction_active=friction_active,
        debt_crash=bool(r['debt_crash']), social_crash=bool(r['social_crash']),
        ledger_gap_max=float(r['ledger_gap_max']),
        A_end_over_GDP=float(r['A_t_arr'][-1] / gdp_end) if gdp_end > 0 else np.nan,
        B_end_over_GDP=float(r['B_gov'][-1] / gdp_end) if gdp_end > 0 else np.nan,
        equity_div_end=float(r['equity_div_arr'][-1]),
        equity_div_end_over_GDP=float(r['equity_div_arr'][-1] / gdp_end) if gdp_end > 0 else np.nan,
        debt_ratio_max=float(r['debt_ratio_max']),
        h_debt_ratio_max=float(r['h_debt_ratio_max']),
    )
    return rec


def main():
    t0 = datetime.datetime.now()
    log.info('=== P5 con_expropriation grid scan start ===')

    # 0. parity 自检（引擎内嵌，只读）
    parity_ok = m.test_parity()
    log.info('engine parity check: %s', 'PASS' if parity_ok else 'FAIL')

    rows = []

    # 1. 复合情景 × A/B/C 全网格
    for scen, fk in SCENARIOS.items():
        n0 = len(rows)
        # A: kappa 诊断
        for gA, kappa, mu in itertools.product(G_A, KAPPAS, MUS):
            rows.append(run_one('A', gA, 0.15, 0.0, kappa, mu, scen, **fk))
        # B: 资本税
        for gA, tau, mu in itertools.product(G_A, TAU_B, MUS):
            rows.append(run_one('B', gA, tau, 0.0, 0.0, mu, scen, **fk))
        # C: 税 + 国有股权
        for gA, tau, theta in itertools.product(G_A, TAU_C, THETA_C):
            rows.append(run_one('C', gA, tau, theta, 0.0, 0.50, scen, **fk))
        log.info('scenario %-9s rows %d', scen, len(rows) - n0)

    # 2. 单维敏感性扫描（C 路，摩擦真正激活处）
    # 2a. theta_max 扫描：gov_loss=0, eta_theta=0，theta=1 请求，tau_K=.15
    for tmax in THETA_MAX_GRID:
        for gA in G_A:
            rows.append(run_one('C', gA, 0.15, 1.0, 0.0, 0.50, 'sens',
                                theta_max=tmax, gov_loss=0.0, eta_theta=0.0,
                                sens_label='sens_theta_max'))
    # 2b. gov_loss 扫描：theta_max=1, eta_theta=0
    for gl in GOV_LOSS_GRID:
        for gA in G_A:
            rows.append(run_one('C', gA, 0.15, 1.0, 0.0, 0.50, 'sens',
                                theta_max=1.0, gov_loss=gl, eta_theta=0.0,
                                sens_label='sens_gov_loss'))
    # 2c. eta_theta 扫描：theta_max=1, gov_loss=0
    for et in ETA_THETA_GRID:
        for gA in G_A:
            rows.append(run_one('C', gA, 0.15, 1.0, 0.0, 0.50, 'sens',
                                theta_max=1.0, gov_loss=0.0, eta_theta=et,
                                sens_label='sens_eta_theta'))

    df = pd.DataFrame(rows)
    log.info('total rows: %d', len(df))

    # ---------- 账本闭合断言 ----------
    gap_max = float(df['ledger_gap_max'].max())
    log.info('ledger_gap_max across grid = %.3e', gap_max)
    assert gap_max <= 1e-8, f'ledger closure broken: {gap_max}'

    # ---------- 主表 ----------
    grid_path = os.path.join(OUT, 'constraint_grid.csv')
    df.to_csv(grid_path, index=False, encoding='utf-8-sig')
    log.info('written %s', grid_path)

    # ---------- failures.csv：保留全部失败/失败门/非单调 ----------
    fail = df[~df['phase2_success']].copy()
    fail_path = os.path.join(OUT, 'failures.csv')
    fail.to_csv(fail_path, index=False, encoding='utf-8-sig')
    log.info('failures: %d / %d -> %s', len(fail), len(df), fail_path)

    # ---------- frontier.csv：各路线/情景/gA 的最低可行融资水平 ----------
    frontier = []
    for (route, scen, gA), sub in df.groupby(['route', 'scenario', 'gA']):
        ok = sub[sub['phase2_success']]
        n_total = len(sub)
        n_ok = len(ok)
        if route == 'A':
            lvl_col = 'kappa'
        elif route == 'B':
            lvl_col = 'tau_K'
        else:
            lvl_col = 'tau_K'
        if n_ok > 0:
            min_lvl = float(ok[lvl_col].min())
            # C 路另记最低可行 theta（tau=0 行）
            min_theta = float(ok[ok['tau_K'] == 0.0]['theta'].min()) \
                if (route == 'C' and (ok['tau_K'] == 0.0).any()) else np.nan
            best = ok.loc[ok['Omega_min'].idxmin()]
            frontier.append(dict(route=route, scenario=scen, gA=gA,
                                 pass_level_min=min_lvl, pass_min_theta=min_theta,
                                 n_success=n_ok, n_total=n_total,
                                 best_Omega_min=float(best['Omega_min']),
                                 best_minC=float(best['minC']),
                                 boundary_gate=best['binding_gate']))
        else:
            worst = sub.loc[sub['Omega_min'].idxmin()]
            frontier.append(dict(route=route, scenario=scen, gA=gA,
                                 pass_level_min=np.nan, pass_min_theta=np.nan,
                                 n_success=0, n_total=n_total,
                                 best_Omega_min=float(worst['Omega_min']),
                                 best_minC=float(worst['minC']),
                                 boundary_gate=worst['binding_gate']))
    fdf = pd.DataFrame(frontier)
    fdf = fdf.sort_values(['route', 'scenario', 'gA'])
    frontier_path = os.path.join(OUT, 'frontier.csv')
    fdf.to_csv(frontier_path, index=False, encoding='utf-8-sig')
    log.info('written %s', frontier_path)

    # ---------- 图 ----------
    make_figures(df)

    # ---------- params.json ----------
    engine_sha = hashlib.sha256(
        open(os.path.join(ENG, 'china_macro_model_p5.py'), 'rb').read()).hexdigest()
    params = dict(
        agent='con_expropriation',
        generated_at=datetime.datetime.now().isoformat(timespec='seconds'),
        engine_sha256=engine_sha,
        base_params=BASE_KW,
        grids=dict(theta_max=THETA_MAX_GRID, gov_loss=GOV_LOSS_GRID,
                   eta_theta=ETA_THETA_GRID, gA=G_A, kappa=KAPPAS, mu=MUS,
                   tau_B=TAU_B, tau_C=TAU_C, theta_C=THETA_C),
        scenarios=SCENARIOS,
        counts=dict(total_rows=int(len(df)), failures=int(len(fail)),
                    successes=int(len(df) - len(fail))),
        ledger_gap_max=gap_max,
    )
    params_path = os.path.join(BASE, 'params.json')
    with open(params_path, 'w', encoding='utf-8') as f:
        json.dump(params, f, ensure_ascii=False, indent=2)
    log.info('written %s', params_path)

    # ---------- 汇总统计供 report 使用 ----------
    def _tuple_key(d):
        return {str(k): v for k, v in d.items()}
    summary = dict(
        total=len(df), failures=len(fail),
        by_route=df.groupby('route').size().to_dict(),
        fail_by_class=fail['failure_class'].value_counts().to_dict(),
        fail_by_route_gate=_tuple_key(fail.groupby(['route', 'binding_gate']).size().to_dict()),
        success_by_scen_route=_tuple_key(df.groupby(['scenario', 'route'])['phase2_success'].mean().to_dict()),
        gap_max=gap_max,
    )
    with open(os.path.join(OUT, '_summary.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2, default=str)

    log.info('=== done in %.1fs ===', (datetime.datetime.now() - t0).total_seconds())
    return df, fdf, fail


# ================= 图 =================
GATE_COLORS = {'none': '#2ca02c', 'omega': '#d62728', 'econ': '#ff7f0e',
                'debt': '#9467bd', 'social': '#1f77b4', 'ledger': '#7f7f7f'}
GATE_LABELS = ['none', 'omega', 'econ', 'debt', 'social', 'ledger']


def make_figures(df):
    # ---- Fig 1: theta_max 敏感性（C 路，theta=1 请求，tau=.15）----
    fig, ax1 = plt.subplots(figsize=(8, 5))
    sub = df[(df['sens_label'] == 'sens_theta_max')]
    for gA in G_A:
        s = sub[sub['gA'] == gA].sort_values('theta_max')
        ax1.plot(s['theta_max'], s['Omega_min'], marker='o', label=f'gA={gA}')
    ax1.axhline(1.0, ls='--', color='k', lw=1, label='Ω=1 gate')
    ax1.set_xlabel('theta_max (public equity cap)')
    ax1.set_ylabel('Omega_min')
    ax1.set_title('Fig.1 theta_max sensitivity: theta=1 requested, C route, tau_K=0.15')
    ax1.legend(fontsize=8, ncol=2)
    ax1.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, 'theta_max_sensitivity.png'), dpi=150)
    plt.close(fig)

    # ---- Fig 2: ideal vs friction（成功率 / 平均 Ω，按路线 × 情景）----
    order = ['ideal', 'mild', 'moderate', 'severe']
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.5), sharey=True)
    for ax, route in zip(axes, ['A', 'B', 'C']):
        sub = df[df['route'] == route]
        rates = [sub[sub['scenario'] == s]['phase2_success'].mean() for s in order]
        om = [sub[sub['scenario'] == s]['Omega_min'].replace([np.inf], np.nan).mean() for s in order]
        x = np.arange(len(order))
        ax.bar(x, rates, color='#4c78a8', alpha=0.85, label='success rate')
        ax2 = ax.twinx()
        ax2.plot(x, om, 'o-', color='#e45756', label='mean Omega_min')
        ax.set_xticks(x); ax.set_xticklabels(order, rotation=20)
        ax.set_title(f'Route {route}')
        ax.set_ylim(0, 1.05); ax2.set_ylabel('mean Omega_min', color='#e45756')
        ax.grid(alpha=0.3)
    axes[0].set_ylabel('phase2 success rate')
    fig.suptitle('Fig.2 Ideal upper bound vs friction scenarios (A kappa / B tax / C equity)')
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, 'ideal_vs_friction.png'), dpi=150)
    plt.close(fig)

    # ---- Fig 3: failure gate map（C 路 gA=.30 切片：tau × theta，2×2 情景）----
    fig, axes = plt.subplots(2, 2, figsize=(10, 8))
    gA_sl = 0.30
    for ax, scen in zip(axes.flat, order):
        sub = df[(df['route'] == 'C') & (df['scenario'] == scen) & (df['gA'] == gA_sl)]
        pivot = sub.pivot_table(index='theta', columns='tau_K', values='binding_gate',
                                aggfunc='first')
        arr = np.full(pivot.shape, np.nan)
        for i, th in enumerate(pivot.index):
            for j, ta in enumerate(pivot.columns):
                g = pivot.loc[th, ta]
                arr[i, j] = GATE_LABELS.index(g) if g in GATE_LABELS else 0
        cmap = matplotlib.colors.ListedColormap([GATE_COLORS[g] for g in GATE_LABELS])
        ax.imshow(arr, cmap=cmap, aspect='auto', vmin=0, vmax=5)
        ax.set_xticks(range(len(pivot.columns))); ax.set_xticklabels(pivot.columns)
        ax.set_yticks(range(len(pivot.index))); ax.set_yticklabels(pivot.index)
        ax.set_xlabel('tau_K'); ax.set_ylabel('theta')
        ax.set_title(f'{scen} (gA={gA_sl})')
    from matplotlib.patches import Patch
    handles = [Patch(color=GATE_COLORS[g], label=g) for g in GATE_LABELS]
    fig.legend(handles=handles, loc='lower center', ncol=6, fontsize=8)
    fig.suptitle('Fig.3 Failure-gate map: C route, tau_K x theta (color = binding gate)')
    fig.tight_layout(rect=[0, 0.06, 1, 0.95])
    fig.savefig(os.path.join(FIG, 'failure_gate_map.png'), dpi=150)
    plt.close(fig)

    # ---- Fig 4: gov_loss / eta_theta 分解（C 路 theta=1, tau=.15）----
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for ax, lab, xcol in zip(axes, ['gov_loss', 'eta_theta'], ['gov_loss', 'eta_theta']):
        sub = df[df['sens_label'] == f'sens_{lab}']
        for gA in G_A:
            s = sub[sub['gA'] == gA].sort_values(xcol)
            ax.plot(s[xcol], s['Omega_min'], marker='s', label=f'gA={gA}')
        ax.axhline(1.0, ls='--', color='k', lw=1)
        ax.set_xlabel(lab); ax.set_ylabel('Omega_min')
        ax.set_title(f'{lab} sweep (theta=1 requested)')
        ax.legend(fontsize=7, ncol=2); ax.grid(alpha=0.3)
    fig.suptitle('Fig.4 Governance loss & growth-suppression decomposition')
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, 'friction_decomposition.png'), dpi=150)
    plt.close(fig)
    log.info('figures written to %s', FIG)


if __name__ == '__main__':
    main()

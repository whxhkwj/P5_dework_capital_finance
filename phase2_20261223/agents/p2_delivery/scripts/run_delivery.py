# -*- coding: utf-8 -*-
"""
P5 Phase 2 / Agent 4 交付模块 —— 可复跑主脚本
================================================
用法：
    python scripts/run_delivery.py
产物（相对本 agent 目录）：
    outputs/zoo_rows.csv, outputs/model_grid.csv, outputs/paths.csv,
    outputs/failures.csv, figs/*.png, logs/run.log, params.json, SHA256SUMS.txt
"""
import os
import sys
import json
import hashlib
import itertools
import numpy as np
import pandas as pd

_HERE = os.path.dirname(os.path.abspath(__file__))
AGENT = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(AGENT, 'engine'))
import delivery_model as dm

OUT = os.path.join(AGENT, 'outputs')
FIG = os.path.join(AGENT, 'figs')
LOG = os.path.join(AGENT, 'logs')
for d in (OUT, FIG, LOG):
    os.makedirs(d, exist_ok=True)

# ---------------------------------------------------------------------------
# 网格定义
# ---------------------------------------------------------------------------
MUS = [0.30, 0.50, 0.80]
PHIS = [0.50, 0.65, 0.80]
LEAKS = [0.00, 0.10, 0.20]
OMITS = [0.00, 0.05, 0.20]
GAS = [0.10, 0.30, 0.60]
FISCALS = ['low', 'mid', 'high']

# 宏观融资键：route, terminal, tau_K, theta
MACRO_KEYS = [
    ('A', 'NA',       0.0, 0.0),   # κ 诊断基准
    ('B', 'T_tax',    0.5, 0.0),
    ('B', 'T_tax',    1.0, 0.0),
    ('C', 'T_equity', 0.0, 1.0),
    ('C', 'T_mixed',  0.5, 0.5),
]

# 每设计的参数扫描定义
def design_grid(design):
    if design == 'existing':
        for phi in PHIS:
            yield dict(phi=phi, univ_rate=float('nan'), taper=float('nan'), bridge_on=False)
    elif design == 'universal':
        for rate, bridge in itertools.product([0.30, 0.50, 0.80], [False, True]):
            yield dict(phi=float('nan'), univ_rate=rate, taper=float('nan'),
                       bridge_on=bridge)
    elif design == 'nit':
        for G, taper in itertools.product([0.30, 0.50, 0.65], [0.30, 0.50]):
            yield dict(phi=G, univ_rate=float('nan'), taper=taper, bridge_on=False)
    elif design == 'public_goods':
        for bundle in [0.30, 0.50, 0.80]:
            yield dict(phi=bundle, univ_rate=float('nan'), taper=float('nan'),
                       bridge_on=False)
    elif design == 'combo':
        yield dict(phi=0.30, univ_rate=0.50, taper=float('nan'), bridge_on=True)


def q_effective(macro, tau, theta):
    den = (tau + theta * (1 - tau)) * macro['cap_inc'][-1]
    if den <= 1e-12:
        return np.nan
    return float(macro['A_t_arr'][-1] / den)


def main():
    log_lines = []
    def log(msg):
        print(msg)
        log_lines.append(msg)

    log('=== P5 Phase2 Agent4 delivery module run ===')
    log(f'agent dir: {AGENT}')

    # 宏观路径缓存
    macro_cache = {}
    for route, terminal, tau, theta in MACRO_KEYS:
        for gA in GAS:
            for fiscal in FISCALS:
                key = (route, terminal, round(tau, 4), round(theta, 4),
                       gA, fiscal)
                macro_cache[key] = dm._engine_macro(
                    route, gA, fiscal, tau_K=tau, theta=theta, terminal=terminal)
    log(f'macro paths cached: {len(macro_cache)}')

    grid_rows = []
    path_store = {}

    for design in dm.DESIGNS:
        for dpar in design_grid(design):
            for mu, leak, omit, gA, fiscal in itertools.product(
                    MUS, LEAKS, OMITS, GAS, FISCALS):
                for route, terminal, tau, theta in MACRO_KEYS:
                    key = (route, terminal, round(tau, 4), round(theta, 4),
                           gA, fiscal)
                    macro = macro_cache[key]
                    r = dm.run_scenario(
                        macro, design, mu=mu, phi=dpar['phi'], leak=leak,
                        omit=omit, gA=gA, fiscal=fiscal,
                        univ_rate=dpar['univ_rate'], taper=dpar['taper'],
                        bridge_on=dpar['bridge_on'])
                    row = dict(
                        agent='p2_delivery', model=design,
                        scenario=f'fiscal={fiscal}|mu={mu}|leak={leak}|omit={omit}',
                        calibration=fiscal, route=route, terminal=terminal,
                        policy_order='NA', gA=gA, tau_K=tau, theta=theta,
                        buyout_year='NA', T=r['T'],
                        viable=r['viable'], phase2_success=r['phase2_success'],
                        Omega_min=r['omega_min'], minC=r['minC'],
                        A_end_over_GDP=r['A_end_over_GDP'],
                        K_end_over_GDP=np.nan, I_end_over_GDP=np.nan,
                        Y_end_index=1.0,
                        C_min_over_Cmin=r['minC'] / dm.CMIN,
                        debt_end_over_GDP=r['debt_end_over_GDP'],
                        inflation_max=np.nan,
                        governance_cost=r['admin_end_over_GDP'],
                        q_effective=q_effective(macro, tau, theta) if route != 'A' else np.nan,
                        tax_base_over_GDP=float(macro['cap_inc'][-1] / macro['GDP'][-1]),
                        coverage_end=r['coverage_end'],
                        legitimacy_pass=bool(r['coverage_end'] >= 0.80
                                            and not r['social_crash']),
                        ledger_gap_max=r['ledger_gap_max'],
                        binding_gate=r['binding_gate'],
                        notes=f"admin_alpha={dm.ADMIN_COST[design]}; "
                              f"pay_lag={dm.PAY_LAG[design]}; "
                              f"bridge={'on' if dpar['bridge_on'] else 'off'}; "
                              f"univ_rate={dpar['univ_rate']}; taper={dpar['taper']}; "
                              f"phi={dpar['phi']}",
                        # 扩展列（model_grid 专用）
                        mu=mu, phi=dpar['phi'], leak=leak, omit=omit,
                        univ_rate=dpar['univ_rate'], taper=dpar['taper'],
                        bridge_on=dpar['bridge_on'], fiscal=fiscal,
                        admin_end_over_GDP=r['admin_end_over_GDP'],
                        bill_end_over_GDP=r['bill_end_over_GDP'],
                        entitlement_end_over_GDP=r['entitlement_end_over_GDP'],
                        bridge_peak=r['bridge_peak'],
                        social_crash=r['social_crash'], debt_ok=r['debt_ok'],
                        admin_alpha=dm.ADMIN_COST[design],
                        pay_lag=dm.PAY_LAG[design],
                    )
                    grid_rows.append(row)

                    # 精选路径：anchor 参数，三条主路线 × 三档 gA
                    if (mu == 0.5 and leak == 0.10 and omit == 0.05
                            and route in ('A', 'B', 'C')
                            and ((design == 'existing' and abs(dpar['phi'] - 0.65) < 1e-9)
                                 or (design == 'universal' and abs(dpar['univ_rate'] - 0.5) < 1e-9 and dpar['bridge_on'])
                                 or (design == 'nit' and abs(dpar['phi'] - 0.5) < 1e-9 and abs(dpar['taper'] - 0.3) < 1e-9)
                                 or (design == 'public_goods' and abs(dpar['phi'] - 0.5) < 1e-9)
                                 or (design == 'combo'))):
                        pkey = (design, route, terminal, round(tau, 4),
                                round(theta, 4), gA)
                        path_store[pkey] = r

    grid = pd.DataFrame(grid_rows)
    log(f'grid rows: {len(grid)}')

    # ------------------------------------------------------------------
    # failures.csv：所有未通过行
    # ------------------------------------------------------------------
    fail = grid[~grid['phase2_success']].copy()
    log(f'failures: {len(fail)} / {len(grid)}')

    # ------------------------------------------------------------------
    # zoo_rows.csv：严格 schema
    # ------------------------------------------------------------------
    SCHEMA = list(pd.read_csv(
        os.path.join(AGENT, '..', '..', 'shared', 'phase2_zoo_schema.csv')).columns)

    def select_zoo(g):
        picks = []
        # 锚点行（base 参数）
        anchor = g[(g['mu'] == 0.5) & (g['leak'] == 0.10) & (g['omit'] == 0.05)
                   & (g['gA'] == 0.30) & (g['calibration'] == 'mid')]
        picks.append(anchor)
        # 成功行中 Ω 最高
        ok = g[g['phase2_success']]
        if len(ok):
            picks.append(ok.sort_values('Omega_min', ascending=False).head(1))
        # 失败行中 minC 最低
        bad = g[~g['phase2_success']]
        if len(bad):
            picks.append(bad.sort_values('minC').head(1))
        # 角点：低 gA × 低财政 × μ=.3 × leak=.2 × omit=.2
        corner = g[(g['gA'] == 0.10) & (g['calibration'] == 'low')
                   & (g['mu'] == 0.30) & (g['leak'] == 0.20) & (g['omit'] == 0.20)]
        if len(corner):
            picks.append(corner)
        return pd.concat(picks, ignore_index=True)

    zoo_parts = []
    for (m, rt, tm), g in grid.groupby(['model', 'route', 'terminal']):
        zoo_parts.append(select_zoo(g))
    zoo = pd.concat(zoo_parts, ignore_index=True)
    zoo = zoo.drop_duplicates(subset=['model', 'route', 'terminal', 'scenario',
                                       'gA', 'calibration', 'mu', 'leak', 'omit',
                                       'phi', 'univ_rate', 'taper', 'bridge_on'])
    zoo = zoo[SCHEMA]
    log(f'zoo rows: {len(zoo)}')

    # ------------------------------------------------------------------
    # paths.csv：精选时间序列
    # ------------------------------------------------------------------
    path_rows = []
    for (design, route, terminal, tau, theta, gA), r in path_store.items():
        for t in range(r['T']):
            path_rows.append(dict(
                model=design, scenario=f'anchor|gA={gA}', route=route,
                terminal=terminal, policy_order='NA', year=t,
                Y=float(r['GDP'][t]), K=np.nan, I=np.nan,
                C=float(r['C'][t]), minC=float(np.min(r['C'][:t + 1])),
                debt=float(r['debt'][t]), inflation=np.nan,
                theta=theta, tau=tau,
                Omega=float(r['Omega'][t]),
                governance=float(r['admin'][t]),
                coverage=float(r['reached'][t] / dm.LS),
                Bnet=float(r['paid'][t]), Avail=float(r['Avail'][t]),
                stress=float(r['stress'][t])))
    paths = pd.DataFrame(path_rows)
    log(f'paths rows: {len(paths)}')

    # ------------------------------------------------------------------
    # 写 CSV
    # ------------------------------------------------------------------
    grid.to_csv(os.path.join(OUT, 'model_grid.csv'), index=False)
    zoo.to_csv(os.path.join(OUT, 'zoo_rows.csv'), index=False)
    fail.to_csv(os.path.join(OUT, 'failures.csv'), index=False)
    paths.to_csv(os.path.join(OUT, 'paths.csv'), index=False)

    # ------------------------------------------------------------------
    # 图
    # ------------------------------------------------------------------
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    # Fig1: 通过率（设计 × 财政能力）
    fig, ax = plt.subplots(figsize=(8, 5))
    designs = dm.DESIGNS
    fiscals = FISCALS
    x = np.arange(len(designs)); w = 0.25
    for i, f in enumerate(fiscals):
        rate = []
        for d in designs:
            sub = grid[(grid['model'] == d) & (grid['calibration'] == f)]
            rate.append(sub['phase2_success'].mean() if len(sub) else 0.0)
        ax.bar(x + (i - 1) * w, rate, w, label=f'fiscal={f}')
    ax.set_xticks(x); ax.set_xticklabels(designs, rotation=20)
    ax.set_ylabel('pass share (phase2_success)'); ax.set_ylim(0, 1)
    ax.set_title('Fig1 Pass rate by delivery design and fiscal capacity')
    ax.legend(); fig.tight_layout()
    fig.savefig(os.path.join(FIG, 'fig1_passrate_design.png'), dpi=150)
    plt.close(fig)

    # Fig2: minC 热力图（低财政，anchor 参数；设计 × gA）
    piv = grid[(grid['calibration'] == 'low') & (grid['mu'] == 0.5)
               & (grid['leak'] == 0.10) & (grid['omit'] == 0.05)]
    # 每设计×gA 取代表：existing φ=.65 / universal rate=.5 bridge on / nit G=.5 taper=.4 / pub .5 / combo
    rep = []
    for d in designs:
        for gA in GAS:
            sub = piv[(piv['model'] == d) & (piv['gA'] == gA)]
            if d == 'existing':
                sub = sub[abs(sub['phi'] - 0.65) < 1e-9]
            elif d == 'universal':
                sub = sub[(abs(sub['univ_rate'] - 0.5) < 1e-9) & sub['bridge_on']]
            elif d == 'nit':
                sub = sub[(abs(sub['phi'] - 0.5) < 1e-9) & (abs(sub['taper'] - 0.3) < 1e-9)]
            elif d == 'public_goods':
                sub = sub[abs(sub['phi'] - 0.5) < 1e-9]
            if len(sub):
                rep.append((d, gA, float(sub['minC'].iloc[0])))
    repdf = pd.DataFrame(rep, columns=['design', 'gA', 'minC'])
    mat = repdf.pivot(index='design', columns='gA', values='minC').reindex(designs)
    fig, ax = plt.subplots(figsize=(7, 5))
    im = ax.imshow(mat.values, cmap='RdYlGn', vmin=0.1, vmax=0.5, aspect='auto')
    ax.set_xticks(range(len(GAS))); ax.set_xticklabels(GAS)
    ax.set_yticks(range(len(designs))); ax.set_yticklabels(designs)
    for i in range(len(designs)):
        for j in range(len(GAS)):
            v = mat.values[i, j]
            if not np.isnan(v):
                ax.text(j, i, f'{v:.3f}', ha='center', va='center')
    ax.axhline(-0.5, color='k'); fig.colorbar(im, label='minC')
    ax.set_title('Fig2 minC by design × gA (low fiscal, anchor params; floor=0.30)')
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig2_minC_heatmap.png'), dpi=150)
    plt.close(fig)

    # Fig3: 轨迹对比（gA=.10, low fiscal, A 路锚点）
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    styles = {'existing': '-', 'universal': '--', 'nit': '-.',
              'public_goods': ':', 'combo': '-'}
    for design in designs:
        pkey = None
        for k in path_store:
            if k[0] == design and k[1] == 'A' and abs(k[5] - 0.10) < 1e-9:
                pkey = k; break
        if pkey is None:
            continue
        r = path_store[pkey]
        ax1.plot(r['C'], styles[design], label=design)
        ax2.plot(r['Omega'], styles[design], label=design)
    ax1.axhline(dm.CMIN, color='r', ls=':', label='Cmin')
    ax1.set_ylabel('C per capita'); ax1.set_title('Fig3 gA=.10 low-fiscal paths (route A)')
    ax1.legend(fontsize=8)
    ax2.axhline(1.0, color='r', ls=':'); ax2.set_ylabel('Ω')
    ax2.set_xlabel('year'); ax2.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig3_paths_ga010.png'), dpi=150)
    plt.close(fig)

    # Fig4: Ω_min vs minC 散点（universal：bridge on/off）
    fig, ax = plt.subplots(figsize=(8, 6))
    uni = grid[grid['model'] == 'universal']
    for br, mk in [(False, 'x'), (True, 'o')]:
        sub = uni[uni['bridge_on'] == br]
        ax.scatter(sub['minC'], sub['Omega_min'], s=18, marker=mk,
                   alpha=0.6, label=f'bridge={"on" if br else "off"}')
    ax.axvline(dm.CMIN, color='r', ls=':'); ax.axhline(1.0, color='r', ls=':')
    ax.set_xlabel('minC'); ax.set_ylabel('Ω_min')
    ax.set_title('Fig4 Universal dividend: Ω_min vs minC (all routes/gA/fiscal)')
    ax.legend(); fig.tight_layout()
    fig.savefig(os.path.join(FIG, 'fig4_universal_frontier.png'), dpi=150)
    plt.close(fig)

    # ------------------------------------------------------------------
    # params.json
    # ------------------------------------------------------------------
    params = dict(
        agent='p2_delivery', phase='P5 Phase2',
        hard_settings=dict(sCap=0, ES=0, EW=0, trans_share=1, T=80,
                           LS=dm.LS, w=dm.W, Cmin=dm.CMIN, dCap=dm.D_CAP,
                           B_gov0=dm.B_GOV0),
        grids=dict(mu=MUS, phi=PHIS, leak=LEAKS, omit=OMITS, gA=GAS,
                   fiscal_capacity=FISCALS,
                   routes=[dict(route=r, terminal=t, tau_K=tau, theta=th)
                           for r, t, tau, th in MACRO_KEYS]),
        fiscal_capacity=dm.FISCAL_CAP,
        admin_alpha=dm.ADMIN_COST,
        pay_lag=dm.PAY_LAG,
        design_notes={
            'existing': 'P4 φ 规则：定向失业者，替代率 φ_t=min(φ,.15+.5u)。',
            'universal': '全民 flat 分红，rate=univ_rate·w；bridge_on 时 10 年 phase-in 并可桥接借款。',
            'nit': '负所得税：保证 G=φ·w， taper 对工资收入递减；自动稳定器。',
            'public_goods': '实物/公共品 bundle=φ·w；μ 为实物转化效率，行政成本最高。',
            'combo': '全民现金 .5w + 公共品 .3w；实物部分转化效率 ×0.9。'},
        accounting=dict(
            Bnet='法定权益账单', admin='α_admin·Bnet', burden='Bnet+admin',
            A_avail='q_cap·A_engine + land + bridge net',
            Omega='A_avail/burden',
            consumption='wage + μ·(1−leak)·delivered/LS',
            ledger='缺口由债务空间补足，超出部分记 ledger_gap（≤1e-8）'),
        assumptions=[
            '宏观路径（GDP/LD/w_real/A_engine）由 Phase1 冻结引擎在中性交付下生成，'
            '交付叠加层不改写就业/产出路径（诊断口径；交付→就业反馈固定）。',
            '主网格摩擦取 ideal 上界：flight_tau/flight_theta/erosion/gov_loss=0；'
            '财政能力通过征管标量 q_cap 与行政成本作用，不沿用 Phase1 线性 flight 乘数。',
            'governance_cost 列记行政成本/GDP；q_effective=A_engine/[(τ+θ(1−τ))·cap_inc]。'],
        sources='v4/unified Params 默认值 + spec §2.4 情景档；无经验点估计。',
    )
    with open(os.path.join(AGENT, 'params.json'), 'w') as f:
        json.dump(params, f, ensure_ascii=False, indent=2)

    # ------------------------------------------------------------------
    # 结论摘要（供 report 引用）
    # ------------------------------------------------------------------
    summary = {}
    for d in designs:
        sub = grid[grid['model'] == d]
        summary[d] = dict(
            n=len(sub), pass_rate=float(sub['phase2_success'].mean()),
            n_pass=int(sub['phase2_success'].sum()),
            min_minC=float(sub['minC'].min()),
            min_Omega=float(sub['Omega_min'].min()),
            pass_low_fiscal=float(sub[sub['calibration'] == 'low']['phase2_success'].mean()),
        )
    # 低 gA × 低财政 下各设计通过情况
    low = grid[(grid['gA'] == 0.10) & (grid['calibration'] == 'low')]
    low_summary = {d: dict(n=int(len(low[low['model'] == d])),
                           n_pass=int(low[low['model'] == d]['phase2_success'].sum()))
                   for d in designs}
    # universal 在低 gA/低财政下：是否任何参数组合通过
    uni_low = low[low['model'] == 'universal']
    uni_low_pass = uni_low[uni_low['phase2_success']]
    # 最低通过组合（低 gA/低财政）
    min_combos = {}
    for d in designs:
        okd = low[(low['model'] == d) & low['phase2_success']]
        if len(okd):
            row = okd.sort_values('Omega_min').iloc[0]
            min_combos[d] = dict(
                mu=float(row['mu']), phi=(None if pd.isna(row['phi']) else float(row['phi'])),
                leak=float(row['leak']), omit=float(row['omit']),
                univ_rate=(None if pd.isna(row['univ_rate']) else float(row['univ_rate'])),
                taper=(None if pd.isna(row['taper']) else float(row['taper'])),
                bridge_on=bool(row['bridge_on']),
                Omega_min=float(row['Omega_min']), minC=float(row['minC']),
                A_end_over_GDP=float(row['A_end_over_GDP']),
                route=row['route'], terminal=row['terminal'])
        else:
            min_combos[d] = None

    log('--- summary ---')
    log(json.dumps(summary, indent=2, ensure_ascii=False))
    log('--- low gA=.10 / low fiscal ---')
    log(json.dumps(low_summary, indent=2, ensure_ascii=False))
    log('--- min passing combos (low gA/low fiscal) ---')
    log(json.dumps(min_combos, indent=2, ensure_ascii=False))

    with open(os.path.join(LOG, 'run.log'), 'w') as f:
        f.write('\n'.join(log_lines))

    # 落盘摘要供 report 使用
    with open(os.path.join(OUT, '_summary.json'), 'w') as f:
        json.dump(dict(summary=summary, low_summary=low_summary,
                       min_combos=min_combos,
                       n_grid=len(grid), n_fail=len(fail), n_zoo=len(zoo),
                       n_paths=len(paths)), f, ensure_ascii=False, indent=2)

    # ------------------------------------------------------------------
    # SHA256SUMS
    # ------------------------------------------------------------------
    def sha256(p):
        h = hashlib.sha256()
        with open(p, 'rb') as f:
            h.update(f.read())
        return h.hexdigest()

    manifest = []
    for rel in ['outputs/zoo_rows.csv', 'outputs/model_grid.csv',
                'outputs/paths.csv', 'outputs/failures.csv', 'params.json',
                'logs/run.log', 'report.md', 'outputs/_summary.json'
                ] + [os.path.join('figs', x) for x in os.listdir(FIG)]:
        p = os.path.join(AGENT, rel)
        if os.path.exists(p):
            manifest.append(f'{sha256(p)}  {rel}')
    with open(os.path.join(AGENT, 'SHA256SUMS.txt'), 'w') as f:
        f.write('\n'.join(manifest) + '\n')

    log('DONE')


if __name__ == '__main__':
    main()

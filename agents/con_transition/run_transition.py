# -*- coding: utf-8 -*-
"""
P5 约束 Agent —— 过渡路径/时间（con_transition）
=================================================
A/B/C 三路过渡路径：从 P4 当前制度 sCap=.12, trans_share=.5, tau_K=.15, theta=0
逐步到彻底去工作化 sCap=0, trans_share=1，并到 tau_K=1 / theta=1。

对照 shock（1 期跳变）与 gradual（5/10/20/30 年 phase-in，T=80，1 期=1 年）。
全部使用引擎路径参数 sCap_path / trans_share_path / tau_K_path / theta_path /
approp_rate_path，不用常数参数冒充路径。

输出：
  outputs/path_grid.csv       全网格（含失败）
  outputs/path_timeseries.csv 代表路径逐期序列
  outputs/frontier.csv        路线 × 变体 × gA 的可行前沿
  outputs/failures.csv        全部失败/陷阱
  logs/run.log                运行日志
  params.json                参数清单
  figs/fig1_timeseries.png    路径 Omega / 消费 / 债务时间序列
  figs/fig2_speed_success.png phase-in 速度 vs 成功率
  figs/fig3_abc_compare.png   A/B/C 对比
  SHA256SUMS.txt              全部产物校验和
"""
import os
import sys
import json
import copy
import hashlib
import logging
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# ---- 路径定位（本脚本目录，禁止写共享根/其他 Agent 目录）----
HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE_DIR = os.path.join(HERE, 'engine')
OUT_DIR = os.path.join(HERE, 'outputs')
LOG_DIR = os.path.join(HERE, 'logs')
FIG_DIR = os.path.join(HERE, 'figs')
for d in (OUT_DIR, LOG_DIR, FIG_DIR):
    os.makedirs(d, exist_ok=True)

sys.path.insert(0, ENGINE_DIR)
import china_macro_model_p5 as M  # noqa: E402

# ---- 日志 ----
log_path = os.path.join(LOG_DIR, 'run.log')
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(message)s',
    handlers=[logging.FileHandler(log_path, mode='w', encoding='utf-8'),
              logging.StreamHandler(sys.stdout)])
log = logging.getLogger('con_transition')

# ================= 全局设定（P5 共享网格口径）=================
T = 80
GA_GRID = [0.145, 0.30, 0.60, 1.00]
SPEEDS = [1, 5, 10, 20, 30]          # 1 = shock（1 期跳变）
SPEED_LABEL = {1: 'shock(1y)', 5: 'gradual(5y)', 10: 'gradual(10y)',
               20: 'gradual(20y)', 30: 'gradual(30y)'}

# 起点（P4 当前制度）与终点（P5 彻底去工作化）
SCAP0, SCAP1 = 0.12, 0.0
TS0, TS1 = 0.5, 1.0
TAU0, TAU1 = 0.15, 1.0
TH0, TH1 = 0.0, 1.0

BASE_KW = dict(
    T=T, chi_endog=False, ration_finance=True,
    transfer_design='existing', univ_rate=0.30,
    phi_max=0.65, phi_base=0.15, resp=0.50,
    eta=0.40, eta_theta=0.0, gov_loss=0.0,
    flight_tau=0.0, flight_theta=0.0, theta_max=1.0,
    transfer_leakage=0.0, coverage_omit=0.0,
    dCap=0.73, B_gov0=0.685, land0=0.036,
)


def lin_path(v0, v1, years):
    """线性 phase-in：t=0 在 v0，t>=years 到 v1；years=1 即 shock。"""
    t = np.arange(T)
    f = np.clip(t / float(years), 0.0, 1.0)
    return v0 + (v1 - v0) * f


def make_params(route, variant, gA, mu, years):
    """按路线/变体构造 ChinaParams 与路径数组。"""
    kw = copy.deepcopy(BASE_KW)
    kw['gA'] = gA
    kw['mu_TM'] = mu
    # 公共路径：sCap .12→0，trans_share .5→1
    kw['sCap_path'] = lin_path(SCAP0, SCAP1, years)
    kw['trans_share_path'] = lin_path(TS0, TS1, years)

    if route == 'A':
        # A kappa：外生 κ 诊断；变体 = κ 路径 .5→1 / 固定 1 / 固定 .5
        kw['financing_mode'] = 'kappa'
        kw['tau_K'] = 0.15
        kw['theta'] = 0.0
        if variant == 'kappa_path':
            kw['approp_rate_path'] = lin_path(0.5, 1.0, years)
            kw['approp_rate'] = 0.5
        elif variant == 'kappa_fixed1':
            kw['approp_rate_path'] = None
            kw['approp_rate'] = 1.0
        elif variant == 'kappa_fixed05':
            kw['approp_rate_path'] = None
            kw['approp_rate'] = 0.5
        else:
            raise ValueError(variant)

    elif route == 'B':
        # B tax：τ^K .15→1，θ=0
        kw['financing_mode'] = 'tax'
        kw['theta'] = 0.0
        kw['tau_K_path'] = lin_path(TAU0, TAU1, years)
        kw['tau_K'] = TAU0

    elif route == 'C':
        # C equity：三种终点
        kw['financing_mode'] = 'equity'
        if variant == 'tau1_theta0':       # 税为主：τ .15→1，θ=0
            kw['tau_K_path'] = lin_path(TAU0, TAU1, years)
            kw['theta_path'] = np.full(T, TH0)
            kw['tau_K'] = TAU0
            kw['theta'] = TH0
        elif variant == 'theta1_tau15':    # 股权为主：θ 0→1，τ=.15
            kw['tau_K_path'] = np.full(T, TAU0)
            kw['theta_path'] = lin_path(TH0, TH1, years)
            kw['tau_K'] = TAU0
            kw['theta'] = TH0
        elif variant == 'mixed':           # 混合：τ .15→.5，θ 0→1
            kw['tau_K_path'] = lin_path(TAU0, 0.5, years)
            kw['theta_path'] = lin_path(TH0, TH1, years)
            kw['tau_K'] = TAU0
            kw['theta'] = TH0
        else:
            raise ValueError(variant)
    else:
        raise ValueError(route)

    return M.ChinaParams(**kw)


# ================= 实验网格 =================
def build_grid():
    rows = []
    # A：gA 4 × κ 变体 3 × 速度 5；mu=.5 固定
    for gA in GA_GRID:
        for variant in ['kappa_path', 'kappa_fixed1', 'kappa_fixed05']:
            for years in SPEEDS:
                rows.append(dict(route='A', variant=variant, gA=gA,
                                 mu=0.5, years=years))
    # B：gA 4 × mu 3 × 速度 5
    for gA in GA_GRID:
        for mu in [0.30, 0.50, 0.80]:
            for years in SPEEDS:
                rows.append(dict(route='B', variant='tau1', gA=gA,
                                 mu=mu, years=years))
    # C：gA 4 × 终点变体 3 × 速度 5；mu=.5 固定
    for gA in GA_GRID:
        for variant in ['tau1_theta0', 'theta1_tau15', 'mixed']:
            for years in SPEEDS:
                rows.append(dict(route='C', variant=variant, gA=gA,
                                 mu=0.5, years=years))
    return rows


def binding_gate(r, cmin):
    if r['Omega_min'] < 1.0 - 1e-12:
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


def run_one(route, variant, gA, mu, years):
    par = make_params(route, variant, gA, mu, years)
    r = M.simulate_china(par)
    cmin = float(r['Cmin'])
    rec = dict(
        agent='con_transition',
        run_id=f"{route}-{variant}-gA{gA}-mu{mu}-yr{years}",
        route=route, variant=variant,
        financing_mode=par.financing_mode,
        gA=gA, tau_K=float(r['tau_K']), theta=float(r['theta']),
        theta_eff=float(r['theta']), kappa=float(par.approp_rate),
        mu_TM=mu, phi_max=par.phi_max, phi_base=par.phi_base,
        resp=par.resp, transfer_design=par.transfer_design,
        univ_rate=par.univ_rate, transfer_leakage=par.transfer_leakage,
        coverage_omit=par.coverage_omit,
        flight_tau=par.flight_tau, flight_theta=par.flight_theta,
        tax_capture_erosion=par.tax_capture_erosion,
        eta=par.eta, eta_theta=par.eta_theta, theta_max=par.theta_max,
        gov_loss=par.gov_loss, dCap=par.dCap, B_gov0=par.B_gov0,
        land0=par.land0, transition_years=years,
        phase2_success=bool(r['phase2_success']),
        Omega_min=float(r['omega_min']),
        minC=float(r['minC']),
        debt_crash=bool(r['debt_crash']),
        social_crash=bool(r['social_crash']),
        econ_crash=bool(r['econ_crash']),
        early_collapse=bool(r['early_collapse']),
        ledger_gap_max=float(r['ledger_gap_max']),
        A_end_over_GDP=float(r['A_t_arr'][-1] / r['GDP'][-1]),
        B_end_over_GDP=float(r['B_gov'][-1] / r['GDP'][-1]),
        debt_ratio_max=float(r['debt_ratio_max']),
        h_debt_ratio_max=float(r['h_debt_ratio_max']),
        omega_min_t=int(r['omega_min_t']),
        stress_peak=float(r['stress_peak']),
        Urem_end=float(r['Urem_end']),
        cov_floor_min=float(r['cov_floor_min']),
        crash_type=str(r['crash_type']),
    )
    rec['binding_gate'] = binding_gate(rec, cmin)
    # 逐期序列（供 timeseries CSV 与图）
    series = dict(
        run_id=rec['run_id'], route=route, variant=variant, gA=gA,
        transition_years=years,
        Omega=r['Omega_arr'], C=r['C'],
        debt_ratio=r['B_gov'] / r['GDP'],
        Hdebt_ratio=r['H_debt'] / r['GDP'],
        available_ration=r['available_ration'],
        coverage_floor=r['cov_floor'], TM=r['TM'],
        ES=r['ES'], EW=r['EW'], Urem=r['Urem'],
        A_t=r['A_t_arr'], B_net=r['B_net_arr'],
        tau_eff=r['tau_eff_arr'], theta_eff=r['theta_eff_arr'],
        sCap_eff=r['sCap_eff_arr'], ts_eff=r['trans_share_eff_arr'],
    )
    return rec, series


def main():
    grid = build_grid()
    log.info('grid size = %d runs (routes A/B/C, speeds %s)', len(grid), SPEEDS)
    records, series_map = [], {}
    for i, g in enumerate(grid):
        rec, series = run_one(**g)
        records.append(rec)
        series_map[rec['run_id']] = series
        if (i + 1) % 30 == 0 or i == 0:
            log.info('[%3d/%3d] %s success=%s Omega_min=%.3f minC=%.3f '
                     'debt_max=%.3f gate=%s',
                     i + 1, len(grid), rec['run_id'], rec['phase2_success'],
                     rec['Omega_min'], rec['minC'], rec['debt_ratio_max'],
                     rec['binding_gate'])

    df = pd.DataFrame(records)
    df.to_csv(os.path.join(OUT_DIR, 'path_grid.csv'), index=False,
              encoding='utf-8-sig')

    # ---------- failures.csv：全部未通过 phase2 的运行 ----------
    fail = df[~df['phase2_success']].copy()
    fail = fail.sort_values(['route', 'variant', 'gA', 'Omega_min'])
    fail.to_csv(os.path.join(OUT_DIR, 'failures.csv'), index=False,
                encoding='utf-8-sig')
    log.info('failures = %d / %d', len(fail), len(df))

    # ---------- frontier.csv：路线 × 变体 × gA 可行前沿 ----------
    frontier_rows = []
    for (route, variant, gA), sub in df.groupby(['route', 'variant', 'gA']):
        ok = sub[sub['phase2_success']]
        best = sub.sort_values(['phase2_success', 'Omega_min'],
                               ascending=[False, False]).iloc[0]
        worst = sub.sort_values(['Omega_min', 'minC']).iloc[0]
        frontier_rows.append(dict(
            route=route, variant=variant, gA=gA,
            n_runs=len(sub), n_success=len(ok),
            success_rate=round(len(ok) / len(sub), 4),
            min_years_success=(int(ok['transition_years'].min())
                               if len(ok) else None),
            best_omega_min=round(float(best['Omega_min']), 4),
            best_minC=round(float(best['minC']), 4),
            best_debt_ratio_max=round(float(best['debt_ratio_max']), 4),
            worst_omega_min=round(float(worst['Omega_min']), 4),
            worst_minC=round(float(worst['minC']), 4),
            best_run_id=best['run_id'], worst_run_id=worst['run_id'],
            worst_binding_gate=worst['binding_gate'],
        ))
    frontier = pd.DataFrame(frontier_rows)
    frontier.to_csv(os.path.join(OUT_DIR, 'frontier.csv'), index=False,
                    encoding='utf-8-sig')

    # ---------- timeseries.csv：代表路径（每路线 best 成功 / 最差陷阱 / shock@gA=.30）----------
    rep_ids = []
    for route in ['A', 'B', 'C']:
        sub = df[df['route'] == route]
        ok = sub[sub['phase2_success']]
        if len(ok):
            best_id = ok.sort_values('Omega_min', ascending=False).iloc[0]['run_id']
            rep_ids.append((route, 'best', best_id))
        worst_id = sub.sort_values(['Omega_min', 'minC']).iloc[0]['run_id']
        rep_ids.append((route, 'worst', worst_id))
        shock = sub[(sub['transition_years'] == 1) & (sub['gA'] == 0.30)]
        if len(shock):
            rep_ids.append((route, 'shock_gA0.30', shock.iloc[0]['run_id']))

    ts_frames = []
    for route, tag, rid in rep_ids:
        s = series_map[rid]
        t = np.arange(T)
        frame = pd.DataFrame({
            'run_id': rid, 'route': route, 'rep_tag': tag,
            'variant': s['variant'], 'gA': s['gA'],
            'transition_years': s['transition_years'],
            't': t, 'Omega': s['Omega'], 'C': s['C'],
            'debt_ratio': s['debt_ratio'], 'Hdebt_ratio': s['Hdebt_ratio'],
            'available_ration': s['available_ration'],
            'coverage_floor': s['coverage_floor'], 'TM': s['TM'],
            'ES': s['ES'], 'EW': s['EW'], 'Urem': s['Urem'],
            'A_t': s['A_t'], 'B_net': s['B_net'],
            'tau_eff': s['tau_eff'], 'theta_eff': s['theta_eff'],
            'sCap_eff': s['sCap_eff'], 'ts_eff': s['ts_eff'],
        })
        ts_frames.append(frame)
    ts = pd.concat(ts_frames, ignore_index=True)
    ts.to_csv(os.path.join(OUT_DIR, 'path_timeseries.csv'), index=False,
              encoding='utf-8-sig')

    # ---------- 图 ----------
    make_fig_timeseries(df, series_map)
    make_fig_speed_success(df)
    make_fig_abc_compare(df, frontier)

    # ---------- params.json ----------
    params = dict(
        agent='con_transition',
        task='transition path / timing (shock vs gradual 5/10/20/30y, T=80)',
        base_state=dict(sCap=SCAP0, trans_share=TS0, tau_K=TAU0, theta=TH0),
        endpoint=dict(sCap=SCAP1, trans_share=TS1,
                      tau_K=TAU1, theta=TH1),
        gA_grid=GA_GRID, speeds=SPEEDS, speed_label=SPEED_LABEL,
        base_kw=BASE_KW,
        routes=dict(
            A='kappa: sCap .12→0, trans_share .5→1, κ .5→1 / fixed 1 / fixed .5',
            B='tax: sCap .12→0, trans_share .5→1, τ^K .15→1, θ=0',
            C='equity: endpoints (τ1,θ0) / (θ1,τ15) / mixed(τ.15→.5,θ0→1)'),
        grid_size=len(df),
        n_success=int(df['phase2_success'].sum()),
        n_fail=int((~df['phase2_success']).sum()),
        ledger_gap_max_overall=float(df['ledger_gap_max'].max()),
    )
    with open(os.path.join(HERE, 'params.json'), 'w', encoding='utf-8') as f:
        json.dump(params, f, ensure_ascii=False, indent=2)

    log.info('DONE: %d runs, %d success, %d fail, ledger_gap_max=%.2e',
             len(df), params['n_success'], params['n_fail'],
             params['ledger_gap_max_overall'])
    return df, frontier, fail, ts


# ================= 图件 =================
ROUTE_COLOR = {'A': '#1f77b4', 'B': '#2ca02c', 'C': '#d62728'}


def make_fig_timeseries(df, series_map):
    """Fig1：每路线 best 成功 / worst 陷阱 / shock 的 Omega、C、债务/GDP。"""
    fig, axes = plt.subplots(3, 3, figsize=(15, 11), sharex=True)
    panels = ['Omega', 'C', 'debt_ratio']
    ylabels = ['Ω = A_avail / B_net', '消费 C（Cmin=0.30 基准线）',
               'B_gov / GDP（dCap=0.73）']
    for j, route in enumerate(['A', 'B', 'C']):
        sub = df[df['route'] == route]
        ok = sub[sub['phase2_success']]
        picks = []
        if len(ok):
            picks.append(('best', ok.sort_values('Omega_min',
                          ascending=False).iloc[0]['run_id'], '-'))
        picks.append(('worst', sub.sort_values(['Omega_min', 'minC'])
                      .iloc[0]['run_id'], '--'))
        shock = sub[(sub['transition_years'] == 1) & (sub['gA'] == 0.30)]
        if len(shock):
            picks.append(('shock', shock.iloc[0]['run_id'], ':'))
        for k, panel in enumerate(panels):
            ax = axes[j, k]
            for tag, rid, ls in picks:
                s = series_map[rid]
                yv = s[panel]
                if panel == 'Omega':
                    # 尾部 Ω 随资本复利发散，显示截断到 3.0（原始序列保留在 CSV）
                    yv = np.minimum(yv, 3.0)
                ax.plot(np.arange(T), yv, ls=ls, lw=1.6,
                        color=ROUTE_COLOR[route],
                        label=f'{tag} ({s["variant"]}, yr{s["transition_years"]})')
            if panel == 'C':
                ax.axhline(0.30, color='gray', ls='-.', lw=0.8)
            if panel == 'debt_ratio':
                ax.axhline(0.73, color='red', ls='-.', lw=0.8)
                ax.set_ylim(0, max(1.0, sub['debt_ratio_max'].max() * 1.1))
            if panel == 'Omega':
                ax.axhline(1.0, color='gray', ls='-.', lw=0.8)
                ax.set_ylim(0, 3.0)
            ax.set_title(f'{route} 路 · {panel}')
            ax.set_ylabel(ylabels[k])
            ax.legend(fontsize=7, loc='best')
            ax.grid(alpha=0.25)
    for ax in axes[-1]:
        ax.set_xlabel('t（年）')
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, 'fig1_timeseries.png'), dpi=150)
    plt.close(fig)


def make_fig_speed_success(df):
    """Fig2：phase-in 速度 vs 成功率（按路线；并按终点变体）。"""
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    # 左：路线
    for route in ['A', 'B', 'C']:
        sub = df[df['route'] == route]
        rates = [sub[sub['transition_years'] == y]['phase2_success'].mean()
                 for y in SPEEDS]
        axes[0].plot(SPEEDS, rates, marker='o', lw=1.8,
                     color=ROUTE_COLOR[route], label=f'{route} 路')
    axes[0].set_xscale('symlog', linthresh=1)
    axes[0].set_xticks(SPEEDS)
    axes[0].set_xticklabels([SPEED_LABEL[y] for y in SPEEDS], rotation=30)
    axes[0].set_ylabel('phase2 成功率')
    axes[0].set_title('过渡速度 vs 成功率（按融资路线）')
    axes[0].set_ylim(-0.05, 1.05)
    axes[0].legend(); axes[0].grid(alpha=0.25)

    # 右：终点变体（C 路三终点 + A κ 变体 + B τ1）
    variant_labels = {
        'kappa_path': 'A: κ .5→1', 'kappa_fixed1': 'A: κ=1 固定',
        'kappa_fixed05': 'A: κ=.5 固定', 'tau1': 'B: τ .15→1',
        'tau1_theta0': 'C: τ=1,θ=0', 'theta1_tau15': 'C: θ=1,τ=.15',
        'mixed': 'C: 混合 τ→.5,θ→1'}
    for variant, lab in variant_labels.items():
        sub = df[df['variant'] == variant]
        if len(sub) == 0:
            continue
        rates = [sub[sub['transition_years'] == y]['phase2_success'].mean()
                 for y in SPEEDS]
        axes[1].plot(SPEEDS, rates, marker='s', lw=1.4, label=lab)
    axes[1].set_xscale('symlog', linthresh=1)
    axes[1].set_xticks(SPEEDS)
    axes[1].set_xticklabels([SPEED_LABEL[y] for y in SPEEDS], rotation=30)
    axes[1].set_ylabel('phase2 成功率')
    axes[1].set_title('过渡速度 vs 成功率（按终点方案）')
    axes[1].set_ylim(-0.05, 1.05)
    axes[1].legend(fontsize=8); axes[1].grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, 'fig2_speed_success.png'), dpi=150)
    plt.close(fig)


def make_fig_abc_compare(df, frontier):
    """Fig3：A/B/C 对比 —— 成功率与最佳 Ω 按 gA / 终点变体。"""
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    ga_labels = [str(g) for g in GA_GRID]
    x = np.arange(len(GA_GRID)); w = 0.25
    for i, route in enumerate(['A', 'B', 'C']):
        sub = df[df['route'] == route]
        rates = [sub[sub['gA'] == g]['phase2_success'].mean() for g in GA_GRID]
        axes[0].bar(x + (i - 1) * w, rates, w,
                    color=ROUTE_COLOR[route], label=f'{route} 路')
    axes[0].set_xticks(x); axes[0].set_xticklabels(ga_labels)
    axes[0].set_xlabel('gA'); axes[0].set_ylabel('phase2 成功率')
    axes[0].set_title('A/B/C 成功率 × gA')
    axes[0].set_ylim(0, 1.05); axes[0].legend(); axes[0].grid(alpha=0.25)

    # 最佳可行 Ω（每 gA 取各路线最佳成功运行）
    variant_order = ['kappa_path', 'kappa_fixed1', 'kappa_fixed05', 'tau1',
                     'tau1_theta0', 'theta1_tau15', 'mixed']
    labels = ['A κ→1', 'A κ=1', 'A κ=.5', 'B τ→1',
              'C τ=1/θ=0', 'C θ=1/τ=.15', 'C 混合']
    vmap = dict(zip(variant_order, labels))
    mat = np.full((len(variant_order), len(GA_GRID)), np.nan)
    for vi, variant in enumerate(variant_order):
        sub = frontier[frontier['variant'] == variant]
        for gi, g in enumerate(GA_GRID):
            s = sub[sub['gA'] == g]
            if len(s):
                mat[vi, gi] = s['best_omega_min'].iloc[0]
    im = axes[1].imshow(mat, aspect='auto', cmap='RdYlGn', vmin=0, vmax=2.5)
    axes[1].set_xticks(np.arange(len(GA_GRID)))
    axes[1].set_xticklabels(ga_labels)
    axes[1].set_yticks(np.arange(len(variant_order)))
    axes[1].set_yticklabels(labels)
    for vi in range(len(variant_order)):
        for gi in range(len(GA_GRID)):
            if not np.isnan(mat[vi, gi]):
                axes[1].text(gi, vi, f'{mat[vi, gi]:.2f}', ha='center',
                             va='center', fontsize=8)
    axes[1].set_title('最佳可行 Ω_min（越深绿越稳）')
    fig.colorbar(im, ax=axes[1], fraction=0.046)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, 'fig3_abc_compare.png'), dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    main()

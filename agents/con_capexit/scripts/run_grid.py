# -*- coding: utf-8 -*-
"""
P5 constraint agent: capital flight / tax-base erosion / investment response.
================================================================================
Runs financing routes A (kappa), B (tax), C (equity) under four joint-reaction
scenarios S0..S3, plus single-factor scans. All failure/crash/non-monotone
rows are retained.

Working dir: agents/con_capexit/
Engine copy: engine/china_macro_model_p5.py (read-only shared foundation).
"""
import os
import sys
import json
import time
import hashlib
import itertools
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
AGENT = os.path.dirname(HERE)
ENGINE = os.path.join(AGENT, 'engine')
sys.path.insert(0, ENGINE)

import china_macro_model_p5 as m  # noqa: E402

OUT = os.path.join(AGENT, 'outputs')
FIG = os.path.join(AGENT, 'figs')
LOG = os.path.join(AGENT, 'logs')
for d in (OUT, FIG, LOG):
    os.makedirs(d, exist_ok=True)

# ----------------------------------------------------------------------------
# Shared defaults (P5 base: sCap=0, trans_share=1, ration_finance=True, T=80)
# ----------------------------------------------------------------------------
DEFAULTS = dict(
    chi_endog=False,
    sCap=0.0,
    trans_share=1.0,
    ration_finance=True,
    T=80,
    eta=0.40,
    theta_max=1.0,
    gov_loss=0.0,
    dCap=0.73,
    B_gov0=0.685,
    land0=0.036,
    transfer_design='existing',
    univ_rate=0.30,
    transfer_leakage=0.0,
    coverage_omit=0.0,
    phi_max=0.65,
    phi_base=0.15,
    resp=0.50,
    tau_ref=0.15,
    theta_ref=0.0,
)

# Joint reaction scenarios: flight_tau, flight_theta, tax_capture_erosion, eta_theta
SCENARIOS = {
    'S0_ideal':  dict(flight_tau=0.0, flight_theta=0.0, tax_capture_erosion=0.0,  eta_theta=0.0),
    'S1_mild':   dict(flight_tau=0.5, flight_theta=0.5, tax_capture_erosion=0.25, eta_theta=0.10),
    'S2_strong': dict(flight_tau=1.0, flight_theta=1.0, tax_capture_erosion=0.50, eta_theta=0.20),
    'S3_severe': dict(flight_tau=1.5, flight_theta=1.5, tax_capture_erosion=0.75, eta_theta=0.30),
}

GA = [0.145, 0.30, 0.60, 1.00, 1.50]
KAPPA = [0.0, 0.25, 0.50, 0.75, 1.00]
TAU_B = [0.0, 0.25, 0.50, 0.75, 1.00]
TAU_C = [0.0, 0.15, 0.50, 0.75, 1.00]
THETA_C = [0.0, 0.15, 0.50, 0.75, 1.00]
MU = [0.30, 0.50, 0.80]

# Single-factor scan grids (other three factors held at S0 = 0)
SCAN_GRIDS = {
    'scan_flight_tau':        ('flight_tau',            [0.0, 0.5, 1.0, 1.5]),
    'scan_flight_theta':      ('flight_theta',         [0.0, 0.5, 1.0, 1.5]),
    'scan_erosion':           ('tax_capture_erosion',   [0.0, 0.25, 0.50, 0.75, 1.00]),
    'scan_eta_theta':         ('eta_theta',             [0.0, 0.10, 0.20, 0.30]),
}


def binding_gate(r, cmin):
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


def run_one(route, gA, tau_K, theta, kappa, mu_TM, scen, scan_tag='grid'):
    kw = dict(DEFAULTS)
    kw.update(SCENARIOS[scen])
    kw.update(gA=gA, tau_K=tau_K, theta=theta, mu_TM=mu_TM)
    if route == 'A':
        kw['financing_mode'] = 'kappa'
        kw['approp_rate'] = kappa
        kw['theta'] = 0.0
    elif route == 'B':
        kw['financing_mode'] = 'tax'
        kw['theta'] = 0.0
    else:
        kw['financing_mode'] = 'equity'
    par = m.ChinaParams(**kw)
    r = m.simulate_china(par)

    q = r['tax_capture']
    A = r['A_t_arr']
    GDP = r['GDP']
    a_end = float(A[-1] / GDP[-1]) if GDP[-1] > 1e-12 else np.nan
    b_end = float(r['B_gov'][-1] / GDP[-1]) if GDP[-1] > 1e-12 else np.nan
    cmin = float(r['Cmin'])
    gate = binding_gate(r, cmin)

    row = dict(
        agent='con_capexit',
        route=route,
        financing_mode=par.financing_mode,
        scenario=scen,
        scan_tag=scan_tag,
        gA=gA, tau_K=tau_K, theta=theta,
        theta_eff=float(r['theta']),
        kappa=kappa, mu_TM=mu_TM,
        phi_max=DEFAULTS['phi_max'], phi_base=DEFAULTS['phi_base'], resp=DEFAULTS['resp'],
        transfer_design=DEFAULTS['transfer_design'], univ_rate=DEFAULTS['univ_rate'],
        transfer_leakage=DEFAULTS['transfer_leakage'], coverage_omit=DEFAULTS['coverage_omit'],
        flight_tau=par.flight_tau, flight_theta=par.flight_theta,
        tax_capture_erosion=par.tax_capture_erosion,
        eta=par.eta, eta_theta=par.eta_theta,
        theta_max=par.theta_max, gov_loss=par.gov_loss,
        dCap=par.dCap, B_gov0=par.B_gov0, land0=par.land0,
        transition_years=0,
        phase2_success=bool(r['phase2_success']),
        Omega_min=float(r['omega_min']),
        minC=float(r['minC']),
        binding_gate=gate,
        debt_crash=bool(r['debt_crash']),
        social_crash=bool(r['social_crash']),
        ledger_gap_max=float(r['ledger_gap_max']),
        A_end_over_GDP=a_end,
        B_end_over_GDP=b_end,
        capture_mean=float(np.mean(q[1:])),
        capture_min=float(np.min(q[1:])),
        capture_end=float(q[-1]),
        A_mean_over_GDP=float(np.mean(A[1:] / GDP[1:])) if np.all(GDP[1:] > 1e-12) else np.nan,
        Cmin=cmin,
        outcome=r['outcome'],
        crash_type=r['crash_type'],
        Urem_end=float(r['Urem_end']),
        debt_ratio_max=float(r['debt_ratio_max']),
        h_debt_ratio_max=float(r['h_debt_ratio_max']),
        stress_peak=float(r['stress_peak']),
    )
    return row


def build_grid():
    rows = []
    # A: kappa diagnostic
    for gA, k, scen in itertools.product(GA, KAPPA, SCENARIOS):
        rows.append(run_one('A', gA, 0.15, 0.0, k, 0.50, scen))
    # B: capital income tax
    for gA, tau, mu, scen in itertools.product(GA, TAU_B, MU, SCENARIOS):
        rows.append(run_one('B', gA, tau, 0.0, 0.0, mu, scen))
    # C: tax + public equity
    for gA, tau, th, scen in itertools.product(GA, TAU_C, THETA_C, SCENARIOS):
        rows.append(run_one('C', gA, tau, th, 0.0, 0.50, scen))
    return rows


def build_scan():
    """Single-factor scans anchored at a central B/C point (and A kappa=.5)."""
    rows = []
    anchors = [
        ('A', 0.60, 0.15, 0.0, 0.50, 0.50),
        ('B', 0.60, 0.50, 0.0, 0.0, 0.50),
        ('C', 0.60, 0.50, 0.50, 0.0, 0.50),
    ]
    for route, gA, tau, th, k, mu in anchors:
        for tag, (factor, vals) in SCAN_GRIDS.items():
            for v in vals:
                kw = dict(DEFAULTS)
                kw.update(SCENARIOS['S0_ideal'])
                kw[factor] = v
                kw.update(gA=gA, tau_K=tau, theta=th, mu_TM=mu)
                if route == 'A':
                    kw['financing_mode'] = 'kappa'; kw['approp_rate'] = k; kw['theta'] = 0.0
                elif route == 'B':
                    kw['financing_mode'] = 'tax'; kw['theta'] = 0.0
                else:
                    kw['financing_mode'] = 'equity'
                par = m.ChinaParams(**kw)
                r = m.simulate_china(par)
                q = r['tax_capture']; A = r['A_t_arr']; GDP = r['GDP']
                cmin = float(r['Cmin'])
                row = dict(
                    agent='con_capexit', route=route, financing_mode=par.financing_mode,
                    scenario='S0_ideal', scan_tag=tag,
                    gA=gA, tau_K=tau, theta=th, theta_eff=float(r['theta']),
                    kappa=k, mu_TM=mu,
                    phi_max=DEFAULTS['phi_max'], phi_base=DEFAULTS['phi_base'], resp=DEFAULTS['resp'],
                    transfer_design=DEFAULTS['transfer_design'], univ_rate=DEFAULTS['univ_rate'],
                    transfer_leakage=DEFAULTS['transfer_leakage'], coverage_omit=DEFAULTS['coverage_omit'],
                    flight_tau=par.flight_tau, flight_theta=par.flight_theta,
                    tax_capture_erosion=par.tax_capture_erosion,
                    eta=par.eta, eta_theta=par.eta_theta,
                    theta_max=par.theta_max, gov_loss=par.gov_loss,
                    dCap=par.dCap, B_gov0=par.B_gov0, land0=par.land0, transition_years=0,
                    phase2_success=bool(r['phase2_success']), Omega_min=float(r['omega_min']),
                    minC=float(r['minC']), binding_gate=binding_gate(r, cmin),
                    debt_crash=bool(r['debt_crash']), social_crash=bool(r['social_crash']),
                    ledger_gap_max=float(r['ledger_gap_max']),
                    A_end_over_GDP=float(A[-1]/GDP[-1]) if GDP[-1] > 1e-12 else np.nan,
                    B_end_over_GDP=float(r['B_gov'][-1]/GDP[-1]) if GDP[-1] > 1e-12 else np.nan,
                    capture_mean=float(np.mean(q[1:])), capture_min=float(np.min(q[1:])),
                    capture_end=float(q[-1]),
                    A_mean_over_GDP=float(np.mean(A[1:]/GDP[1:])) if np.all(GDP[1:] > 1e-12) else np.nan,
                    Cmin=cmin, outcome=r['outcome'], crash_type=r['crash_type'],
                    Urem_end=float(r['Urem_end']), debt_ratio_max=float(r['debt_ratio_max']),
                    h_debt_ratio_max=float(r['h_debt_ratio_max']), stress_peak=float(r['stress_peak']),
                )
                rows.append(row)
    return rows


def main():
    t0 = time.time()
    log_lines = []

    def log(msg):
        line = f'[{time.strftime("%H:%M:%S")}] {msg}'
        print(line)
        log_lines.append(line)

    log('P5 con_capexit: build grid A/B/C x S0..S3')
    grid = build_grid()
    log(f'grid rows: {len(grid)}')

    log('build single-factor scans')
    scan = build_scan()
    log(f'scan rows: {len(scan)}')

    df = pd.DataFrame(grid + scan)

    # Pair each non-ideal row with its S0 ideal twin (grid only)
    ideal = df[(df.scenario == 'S0_ideal') & (df.scan_tag == 'grid')].copy()
    keycols = ['route', 'gA', 'tau_K', 'theta', 'kappa', 'mu_TM']
    ideal_idx = ideal.set_index(keycols)
    for c in ['A_end_over_GDP', 'A_mean_over_GDP', 'Omega_min', 'phase2_success', 'capture_mean']:
        df[c + '_ideal'] = np.nan
    for i, row in df.iterrows():
        if row['scan_tag'] != 'grid':
            continue
        key = tuple(row[k] for k in keycols)
        if key in ideal_idx.index:
            ir = ideal_idx.loc[key]
            df.at[i, 'A_end_over_GDP_ideal'] = ir['A_end_over_GDP']
            df.at[i, 'A_mean_over_GDP_ideal'] = ir['A_mean_over_GDP']
            df.at[i, 'Omega_min_ideal'] = ir['Omega_min']
            df.at[i, 'success_ideal'] = bool(ir['phase2_success'])
            df.at[i, 'capture_mean_ideal'] = ir['capture_mean']

    # Effective A_t loss vs ideal
    df['A_loss_end_pct'] = np.where(
        df['A_end_over_GDP_ideal'].abs() > 1e-12,
        1.0 - df['A_end_over_GDP'] / df['A_end_over_GDP_ideal'], np.nan)
    df['A_loss_mean_pct'] = np.where(
        df['A_mean_over_GDP_ideal'].abs() > 1e-12,
        1.0 - df['A_mean_over_GDP'] / df['A_mean_over_GDP_ideal'], np.nan)
    df['capture_loss_pct'] = 1.0 - df['capture_mean'] / df['capture_mean_ideal'].replace(0, np.nan)

    # Ledger hard check
    bad = df[df.ledger_gap_max > 1e-8]
    log(f'ledger_gap_max > 1e-8 rows: {len(bad)} (hard condition)')
    if len(bad):
        log('WARNING: ledger closure violated in above rows')

    # ---- constraint_grid.csv : all rows ----
    grid_df = df[df.scan_tag == 'grid'].copy()
    grid_df.to_csv(os.path.join(OUT, 'constraint_grid.csv'), index=False, encoding='utf-8-sig')

    # ---- failures.csv : retained failures ----
    fail = grid_df[~grid_df.phase2_success].copy()
    fail.to_csv(os.path.join(OUT, 'failures.csv'), index=False, encoding='utf-8-sig')

    # ---- frontier.csv : minimal pass parameter per route x scenario x gA ----
    frontier_rows = []
    for route in ['A', 'B', 'C']:
        sub = grid_df[grid_df.route == route]
        for scen in SCENARIOS:
            for gA in GA:
                ss = sub[(sub.scenario == scen) & (sub.gA == gA)]
                if route == 'A':
                    passed = ss[ss.phase2_success].sort_values('kappa')
                    k_star = float(passed.kappa.iloc[0]) if len(passed) else np.nan
                    rec = passed.iloc[0] if len(passed) else ss.sort_values('Omega_min', ascending=False).iloc[0]
                    frontier_rows.append(dict(
                        route=route, scenario=scen, gA=gA,
                        pass_var='kappa', pass_value=k_star,
                        Omega_min=float(rec.Omega_min), minC=float(rec.minC),
                        binding_gate=rec.binding_gate, phase2_success=bool(rec.phase2_success),
                        A_end_over_GDP=float(rec.A_end_over_GDP),
                        capture_mean=float(rec.capture_mean),
                        tau_star=np.nan, theta_star=np.nan, mu_TM=0.50))
                elif route == 'B':
                    for mu in MU:
                        s2 = ss[ss.mu_TM == mu]
                        passed = s2[s2.phase2_success].sort_values('tau_K')
                        t_star = float(passed.tau_K.iloc[0]) if len(passed) else np.nan
                        rec = passed.iloc[0] if len(passed) else s2.sort_values('Omega_min', ascending=False).iloc[0]
                        frontier_rows.append(dict(
                            route=route, scenario=scen, gA=gA, mu_TM=mu,
                            pass_var='tau_K', pass_value=t_star,
                            Omega_min=float(rec.Omega_min), minC=float(rec.minC),
                            binding_gate=rec.binding_gate, phase2_success=bool(rec.phase2_success),
                            A_end_over_GDP=float(rec.A_end_over_GDP),
                            capture_mean=float(rec.capture_mean),
                            tau_star=t_star, theta_star=np.nan, kappa=np.nan))
                else:
                    # C: minimal tau for each theta; record corner outcomes
                    for th in THETA_C:
                        s2 = ss[ss.theta == th]
                        passed = s2[s2.phase2_success].sort_values('tau_K')
                        t_star = float(passed.tau_K.iloc[0]) if len(passed) else np.nan
                        rec = passed.iloc[0] if len(passed) else s2.sort_values('Omega_min', ascending=False).iloc[0]
                        frontier_rows.append(dict(
                            route=route, scenario=scen, gA=gA, theta=th, mu_TM=0.50,
                            pass_var='tau_K|theta', pass_value=t_star,
                            Omega_min=float(rec.Omega_min), minC=float(rec.minC),
                            binding_gate=rec.binding_gate, phase2_success=bool(rec.phase2_success),
                            A_end_over_GDP=float(rec.A_end_over_GDP),
                            capture_mean=float(rec.capture_mean),
                            tau_star=t_star, theta_star=th, kappa=np.nan))
    frontier = pd.DataFrame(frontier_rows)
    frontier.to_csv(os.path.join(OUT, 'frontier.csv'), index=False, encoding='utf-8-sig')

    # Scan CSV
    df[df.scan_tag != 'grid'].to_csv(os.path.join(OUT, 'single_factor_scan.csv'),
                                     index=False, encoding='utf-8-sig')

    # Summary counters
    log(f'total rows: {len(df)} | grid: {len(grid_df)} | failures: {len(fail)} | scan: {len(scan)}')
    for scen in SCENARIOS:
        s = grid_df[grid_df.scenario == scen]
        log(f'  {scen}: success={int(s.phase2_success.sum())}/{len(s)} '
            f'gate counts={dict(s.binding_gate.value_counts())}')

    # ---- params.json ----
    params = dict(
        agent='con_capexit',
        engine='engine/china_macro_model_p5.py',
        engine_sha256=hashlib.sha256(open(os.path.join(ENGINE, 'china_macro_model_p5.py'), 'rb').read()).hexdigest(),
        defaults=DEFAULTS,
        scenarios=SCENARIOS,
        grids=dict(gA=GA, kappa=KAPPA, tau_B=TAU_B, tau_C=TAU_C, theta_C=THETA_C, mu=MU),
        scan_grids={k: dict(factor=f, values=v) for k, (f, v) in SCAN_GRIDS.items()},
        ledger_hard_condition='ledger_gap_max <= 1e-8',
        row_count=len(df),
        grid_count=len(grid_df),
        failure_count=len(fail),
    )
    with open(os.path.join(AGENT, 'params.json'), 'w', encoding='utf-8') as f:
        json.dump(params, f, ensure_ascii=False, indent=2)

    with open(os.path.join(LOG, 'run.log'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(log_lines) + '\n')

    log(f'done in {time.time()-t0:.1f}s')
    return df, frontier, fail


if __name__ == '__main__':
    main()

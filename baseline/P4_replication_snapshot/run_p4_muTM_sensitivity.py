# -*- coding: utf-8 -*-
"""V4 increment: sensitivity to the transfer-payment consumption conversion rate mu_TM.

Scope (headline Plan A mixed-channel scenario, trans_share=0.50):
  - kappa* surface over the main gA grid x tau grid (same feasibility rule as e3);
  - full-grid kappa* envelope at tau=0.50;
  - pass-set scan on [0.001, 1.50] step 0.001 (same planA rule as the model zoo);
  - channel decomposition at gA=0.30, tau=0.50.

mu_TM enters current consumption / disposable income only:
  unified L141 (t=0) and L278 (Yd -> C[t]); the non-consumed fraction (1-mu_TM)*TM
  is NOT routed to any savings stock, wealth account or administrative cost in this
  codebase -- it simply leaves current consumption. The v4 engine legacy default is
  mu_TM=0.70 (double_task_sim_v4.py:73); the unified engine overrides it to 0.50
  (double_task_sim_unified.py:68). mu_TM is a behavioural/calibration parameter with
  no single external estimate anchor.

Outputs (absolute dirs set below):
  outputs/p4_muTM_sensitivity.csv  surface + envelope + channel rows
  outputs/p4_muTM_passset.csv      pass/fail intervals per mu_TM
  figures/fig_muTM_sensitivity.{png,pdf}
"""
import os, csv, importlib.util, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'outputs')
FIG = os.path.join(HERE, 'figures')
os.makedirs(OUT, exist_ok=True); os.makedirs(FIG, exist_ok=True)

spec = importlib.util.spec_from_file_location('m', os.path.join(HERE, 'china_macro_model_p4.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

GA_MAIN = (0.10, 0.145, 0.20, 0.30, 0.40, 0.50, 0.60, 0.80, 1.00)
GA_FULL = (0.10, 0.145, 0.20, 0.30, 0.40, 0.50, 0.60, 0.80, 1.00,
           1.05, 1.10, 1.15, 1.20, 1.225, 1.25, 1.30, 1.40, 1.50)
TAUS = (0.0, 0.25, 0.50, 0.75, 1.0)
MU_GRID = (0.30, 0.40, 0.50, 0.60, 0.70, 0.80)
GA_SCAN = np.round(np.arange(0.001, 1.5005, 0.001), 4)


def run(g, ts, k, mu):
    return m.simulate_china(m.ChinaParams(tau=0.15, chi_endog=False, gA=g, trans_share=ts,
                                          ration_finance=True, approp_rate=k, mu_TM=mu))


def ok_e3(r):
    """Feasibility rule used by p4_e3_kappa_frontier.py."""
    return bool(r['phase2_success'] and r['minC'] >= r['Cmin'] - 1e-12
                and r['omega_min'] >= 1.0 - 1e-12)


def ok_planA(r):
    """Plan A rule used by the model zoo pass-set scan."""
    return bool(r['phase2_success'])


def kstar(g, ts, mu, hi=1.0):
    r_hi = run(g, ts, hi, mu)
    if not ok_e3(r_hi):
        return np.nan, r_hi
    lo, hi = 0.0, hi
    for _ in range(20):
        mid = 0.5 * (lo + hi)
        if ok_e3(run(g, ts, mid, mu)): hi = mid
        else: lo = mid
    r = run(g, ts, hi, mu)
    return hi, r


surface_rows, passset_rows = [], []
t0 = time.time()
for mu in MU_GRID:
    print('=== mu_TM = %.2f ===' % mu, flush=True)
    # main grid surface
    for ts in TAUS:
        for g in GA_MAIN:
            k, r = kstar(g, ts, mu)
            kk = '' if np.isnan(k) else round(float(k), 4)
            surface_rows.append(dict(
                mu_TM=mu, gA=g, trans_share=ts, kappa_star=kk,
                minC_at_star=round(float(r['minC']), 4),
                omega_min=round(float(r['omega_min']), 4),
                Cend=round(float(r['C'][-1]), 4),
                ES_end=round(float(r['ES'][-1]), 4),
                EW_end=round(float(r['EW'][-1]), 4),
                tmrec_end=round(float(r['tm_recipients'][-1]), 4),
                GDPtot_end=round(float(r['GDP_total'][-1]), 4),
                GDP_end=round(float(r['GDP'][-1]), 4), kind='surface'))
    # 18-speed envelope at tau=.50
    vals = [kstar(g, 0.50, mu)[0] for g in GA_FULL]
    env = float(np.nanmax(vals)) if any(not np.isnan(v) for v in vals) else np.nan
    k_e, r_e = kstar(0.30, 0.50, mu)
    surface_rows.append(dict(
        mu_TM=mu, gA=1.50, trans_share=0.50, kappa_star=round(env, 4),
        minC_at_star='' if r_e is None else round(float(r_e['minC']), 4),
        omega_min='' if r_e is None else round(float(r_e['omega_min']), 4),
        Cend='' if r_e is None else round(float(r_e['C'][-1]), 4),
        ES_end='' if r_e is None else round(float(r_e['ES'][-1]), 4),
        EW_end='' if r_e is None else round(float(r_e['EW'][-1]), 4),
        tmrec_end='' if r_e is None else round(float(r_e['tm_recipients'][-1]), 4),
        GDPtot_end='' if r_e is None else round(float(r_e['GDP_total'][-1]), 4),
        GDP_end='' if r_e is None else round(float(r_e['GDP'][-1]), 4),
        kind='envelope_18speeds_tau050'))
    # pass-set scan (M3 mixed channel, planA)
    ps = np.array([ok_planA(run(float(g), 0.50, 0.50, mu)) for g in GA_SCAN])
    start = GA_SCAN[0]; cur = bool(ps[0])
    for i in range(1, len(GA_SCAN)):
        if bool(ps[i]) != cur:
            passset_rows.append(dict(mu_TM=mu, gA_from=float(start), gA_to=float(GA_SCAN[i-1]),
                                     pass_own=cur))
            start = GA_SCAN[i]; cur = bool(ps[i])
    passset_rows.append(dict(mu_TM=mu, gA_from=float(start), gA_to=float(GA_SCAN[-1]), pass_own=cur))
    fails = [(float(GA_SCAN[i]),) for i in range(len(ps)) if not ps[i]]
    if fails:
        print('  fail island: %.3f - %.3f (%d failing speeds)' % (fails[0][0], fails[-1][0], len(fails)))
    else:
        print('  no failing speed on [0.001,1.50]')
    print('  envelope kappa*=%.4f  elapsed=%.1fs' % (env, time.time()-t0), flush=True)

fields = ['mu_TM','gA','trans_share','kappa_star','minC_at_star','omega_min','Cend',
          'ES_end','EW_end','tmrec_end','GDPtot_end','GDP_end','kind']
with open(os.path.join(OUT, 'p4_muTM_sensitivity.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(surface_rows)
with open(os.path.join(OUT, 'p4_muTM_passset.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['mu_TM','gA_from','gA_to','pass_own']); w.writeheader(); w.writerows(passset_rows)
print('surface rows=%d passset rows=%d total elapsed=%.1fs' % (len(surface_rows), len(passset_rows), time.time()-t0))

# ---- figure: kappa* envelope and minC at gA=.30 tau=.50 vs mu_TM ----
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as _fm
if getattr(_fm.FontManager.findfont, '_aio_mpl_fontconfig_patched', False):
    def _stock_findfont(self, prop, fontext='ttf', directory=None, fallback_to_default=True,
                        rebuild_if_missing=True):
        rc_params = [matplotlib.rcParams['font.%s' % k] for k in (
            'family','style','variant','weight','stretch','size',
            'serif','sans-serif','cursive','fantasy','monospace')]
        rc_params = tuple(tuple(e) if isinstance(e, list) else e for e in rc_params)
        out = _fm.FontManager._findfont_cached(self, prop, fontext, directory, fallback_to_default,
                                               rebuild_if_missing, rc_params)
        if hasattr(out, 'to_exception'): raise out.to_exception()
        return out
    _fm.FontManager.findfont = _stock_findfont; _fm.findfont = _fm.fontManager.findfont

env_by = [next(r['kappa_star'] for r in surface_rows if r['mu_TM'] == mu and r['kind'] == 'envelope_18speeds_tau050') for mu in MU_GRID]
minc_by = [next(r['minC_at_star'] for r in surface_rows if r['mu_TM'] == mu and r['kind'] == 'envelope_18speeds_tau050') for mu in MU_GRID]
fig, ax = plt.subplots(1, 2, figsize=(9.5, 3.8))
ax[0].plot(MU_GRID, env_by, '-o', color='#1f4e79', label='envelope $\\kappa^*$')
ax[0].set_xlabel('$\\mu_{TM}$ (transfer-payment consumption MPC)')
ax[0].set_ylabel('envelope $\\kappa^*$ (18 speeds, $\\tau$=0.50)')
ax[0].set_title('Appropriation frontier')
ax[0].grid(alpha=0.3)
ax[1].plot(MU_GRID, minc_by, '-s', color='#c55a11', label='minC at $g_A$=0.30')
ax[1].set_xlabel('$\\mu_{TM}$')
ax[1].set_ylabel('minimum consumption $C_{min}$')
ax[1].set_title('Floor consumption')
ax[1].grid(alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'fig_muTM_sensitivity.png'), dpi=300, bbox_inches='tight')
fig.savefig(os.path.join(FIG, 'fig_muTM_sensitivity.pdf'), bbox_inches='tight')
print('figure saved.')

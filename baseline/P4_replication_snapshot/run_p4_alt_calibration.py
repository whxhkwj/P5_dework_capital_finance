"""P4 E8: alternative institutional calibration for external comparison (Plan A net-cost coverage).

Baseline: China benchmark as in the main text (tau=.15, chi_endog=False).
Alternative B (limited state-employment / low land revenue / higher workfare
and transfer floors): sCap=.06, wW=.95, phi_base=.20, land0=.01,
B_gov0=.50, dCap=.70. Other settings remain at the China benchmark.

Criterion: phase2_success (Plan A: Omega_t = kappa*Y_t/B_net_t >= 1 for all t>=1,
consumption floor, no debt/social crash).
Computes kappa*(gA, tau) on the same 18-speed grid and five tau values as the
main frontier. Writes outputs/p4_e8_alt_calibration.csv and prints envelopes.
"""
import csv, os, importlib.util
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('m', os.path.join(HERE, 'china_macro_model_p4.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

ALT = dict(sCap=0.06, wW=0.95, phi_base=0.20, land0=0.01,
           B_gov0=0.50, dCap=0.70)
GA = [0.10, 0.145, 0.20, 0.30, 0.40, 0.50, 0.60, 0.80, 1.00,
      1.05, 1.10, 1.15, 1.20, 1.225, 1.25, 1.30, 1.40, 1.50]
TAUS = [0.0, 0.25, 0.50, 0.75, 1.0]


def ok(r):
    return bool(r['phase2_success'])


def run(g, ts, k, params):
    p = m.ChinaParams(tau=0.15, chi_endog=False, gA=g, trans_share=ts,
                      ration_finance=True, approp_rate=k, **params)
    return m.simulate_china(p)


def kstar(g, ts, params):
    lo, hi = 0.0, 1.0
    if not ok(run(g, ts, hi, params)):
        return np.nan, None
    for _ in range(20):
        mid = 0.5 * (lo + hi)
        if ok(run(g, ts, mid, params)):
            hi = mid
        else:
            lo = mid
    r = run(g, ts, hi, params)
    return hi, r


rows = []
for label, params in [('China_baseline', {}), ('Alt_B_limited_state', ALT)]:
    for g in GA:
        for ts in TAUS:
            k, r = kstar(g, ts, params)
            rows.append(dict(calibration=label, gA=g, trans_share=ts,
                             kappa_star=round(float(k), 4) if k == k else '',
                             minC_at_star=round(float(r['minC']), 4) if r else '',
                             omega_min=round(float(r['omega_min']), 4) if r else '',
                             debt_max=round(float(r['debt_ratio_max']), 4) if r else ''))

with open(os.path.join(HERE, 'outputs', 'p4_e8_alt_calibration.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)

print('=== Envelopes over gA 0.10-1.50 ===')
for label in ('China_baseline', 'Alt_B_limited_state'):
    env = []
    for ts in TAUS:
        vals = [d['kappa_star'] for d in rows if d['calibration'] == label and d['trans_share'] == ts and d['kappa_star'] != '']
        env.append(max(vals))
    print(label, [round(x, 4) for x in env])
print('=== Main-grid (gA<=1.0) envelopes ===')
for label in ('China_baseline', 'Alt_B_limited_state'):
    env = []
    for ts in TAUS:
        vals = [d['kappa_star'] for d in rows if d['calibration'] == label and d['trans_share'] == ts and d['gA'] <= 1.0 and d['kappa_star'] != '']
        env.append(max(vals))
    print(label, [round(x, 4) for x in env])
print('=== Selected rows ===')
for d in rows:
    if d['gA'] in (0.30, 0.60, 1.00, 1.20, 1.50) and d['trans_share'] in (0.0, 0.5, 1.0):
        print(d)
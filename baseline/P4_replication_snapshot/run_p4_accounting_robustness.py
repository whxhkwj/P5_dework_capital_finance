# -*- coding: utf-8 -*-
"""P4 E9: coverage-accounting decomposition (gross bill vs net bill; Y^tot base vs Y base).

The Plan A criterion replaces the gross ration bill B = w_S*ES + w_W*EW + TM on the
total-output base Y^tot = Y + Y^S by the net-cost bill B_net = es_fiscal + w_W*EW + TM
on the GDP base Y.  This script isolates the two changes.  Economics are identical in
all four variants (the appropriation always enters the budget as A_t = kappa*Y_t); only
the coverage test differs:

  V1 gross_bill_Ytot : Omega = kappa*Y^tot / B        (old manuscript definition)
  V2 gross_bill_Y    : Omega = kappa*Y     / B
  V3 net_bill_Ytot   : Omega = kappa*Y^tot / B_net
  V4 net_bill_Y      : Omega = kappa*Y     / B_net    (Plan A, headline)

Criterion in every variant: Omega_t >= 1 for all t>=1, min C >= Cmin, no debt crash,
no social crash.  Writes outputs/p4_e9_accounting_robustness.csv
"""
import csv, os, importlib.util
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('m', os.path.join(HERE, 'china_macro_model_p4.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

GA_SEL = (0.145, 0.30, 0.68, 0.96)
GA_FULL = [0.10, 0.145, 0.20, 0.30, 0.40, 0.50, 0.60, 0.80, 1.00,
           1.05, 1.10, 1.15, 1.20, 1.225, 1.25, 1.30, 1.40, 1.50]
VARIANTS = ('gross_bill_Ytot', 'gross_bill_Y', 'net_bill_Ytot', 'net_bill_Y')


def sim(g, k, ts=0.5):
    return m.simulate_china(m.ChinaParams(tau=0.15, chi_endog=False, gA=g, trans_share=ts,
                                          ration_finance=True, approp_rate=k))


def omega_vec(r, variant):
    kg = r['approp_rate_used'] if 'approp_rate_used' in r else None
    # kappa is not stored in r; recompute the numerator from the budget identity
    k = float(r['_kappa'])
    Bgross = np.asarray(r['ration_work']) + np.asarray(r['ration_transfer'])
    Bnet = np.asarray(r['B_net_arr'])
    Y = np.asarray(r['GDP']); Ytot = np.asarray(r['GDP_total'])
    num = k * (Ytot if variant.endswith('Ytot') else Y)
    den = Bnet if variant.startswith('net') else Bgross
    with np.errstate(divide='ignore', invalid='ignore'):
        om = np.where(den > 1e-12, num / den, np.inf)
    return om[1:]


def ok_variant(r, variant):
    if r['minC'] < r['Cmin'] - 1e-12 or r['debt_crash'] or r['social_crash']:
        return False
    return bool(np.min(omega_vec(r, variant)) >= 1.0 - 1e-12)


def kstar(g, variant, ts=0.5):
    lo, hi = 0.0, 1.0
    r_hi = sim(g, hi, ts); r_hi['_kappa'] = hi
    if not ok_variant(r_hi, variant):
        return np.nan, None
    for _ in range(20):
        mid = 0.5 * (lo + hi)
        r = sim(g, mid, ts); r['_kappa'] = mid
        if ok_variant(r, variant): hi = mid
        else: lo = mid
    r = sim(g, hi, ts); r['_kappa'] = hi
    return hi, r


rows = []
for g in GA_SEL:
    for variant in VARIANTS:
        k, r = kstar(g, variant)
        rows.append(dict(gA=g, trans_share=0.5, variant=variant,
                         kappa_star=round(float(k), 4),
                         minC_at_star=round(float(r['minC']), 4),
                         min_omega_at_star=round(float(np.min(omega_vec(r, variant))), 4),
                         kind='selected_speed'))
# envelope over the 18-speed grid at tau=0.50 for every variant
for variant in VARIANTS:
    vals = []
    for g in GA_FULL:
        k, _ = kstar(g, variant)
        vals.append(k)
    rows.append(dict(gA=1.50, trans_share=0.5, variant=variant,
                     kappa_star=round(float(np.nanmax(vals)), 4),
                     minC_at_star='', min_omega_at_star='', kind='envelope_18speeds_tau050'))

with open(os.path.join(HERE, 'outputs', 'p4_e9_accounting_robustness.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

print('%-18s %10s %10s %10s %10s' % ('variant', 'g=.145', 'g=.30', 'g=.68', 'g=.96'))
for v in VARIANTS:
    sel = {d['gA']: d['kappa_star'] for d in rows if d['variant'] == v and d['kind'] == 'selected_speed'}
    print('%-18s %10.4f %10.4f %10.4f %10.4f' % (v, sel[0.145], sel[0.30], sel[0.68], sel[0.96]))
print('envelope (18 speeds, tau=.50):')
for v in VARIANTS:
    d = [d for d in rows if d['variant'] == v and d['kind'].startswith('envelope')][0]
    print('  %-18s %.4f' % (v, d['kappa_star']))
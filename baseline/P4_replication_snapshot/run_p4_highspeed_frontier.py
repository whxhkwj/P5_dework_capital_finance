# -*- coding: utf-8 -*-
"""High-speed extension of the appropriation frontier (gA up to 1.5), Plan A net-cost coverage.

Criterion: phase2_success with Omega_t = kappa*Y_t/B_net_t >= 1 for all t>=1 (plus floor/debt/social).
Reports the envelope kappa_bar(tau) = max_{gA in [0.10, 1.50]} kappa*(gA, tau)
and the main-grid envelope over gA <= 1.0.
Outputs/p4_e7_highspeed_frontier.csv: gA, trans_share, kappa_star, minC_at_star, omega_min
"""
import os, csv, importlib.util
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('m', os.path.join(HERE, 'china_macro_model_p4.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


def ok(g, ts, k):
    r = m.simulate_china(m.ChinaParams(tau=0.15, chi_endog=False, gA=g, trans_share=ts,
                                       ration_finance=True, approp_rate=k))
    return bool(r['phase2_success']), r


gs = [0.10, 0.145, 0.20, 0.30, 0.40, 0.50, 0.60, 0.80, 1.00,
      1.05, 1.10, 1.125, 1.15, 1.175, 1.20, 1.225, 1.25, 1.275, 1.30, 1.35, 1.40, 1.45, 1.50]
taus = [0.0, 0.25, 0.5, 0.75, 1.0]
rows = []
for ts in taus:
    for g in gs:
        lo, hi = 0.0, 0.9
        for _ in range(20):
            mid = (lo + hi) / 2
            if ok(g, ts, mid)[0]:
                hi = mid
            else:
                lo = mid
        r = ok(g, ts, hi)[1]
        rows.append(dict(gA=g, trans_share=ts, kappa_star=round(hi, 4),
                         minC_at_star=round(r['minC'], 4),
                         omega_min=round(float(r['omega_min']), 4)))
        print(ts, g, round(hi, 4), flush=True)
with open(os.path.join(HERE, 'outputs', 'p4_e7_highspeed_frontier.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['gA', 'trans_share', 'kappa_star', 'minC_at_star', 'omega_min'])
    w.writeheader(); w.writerows(rows)
print('ENVELOPES (full grid gA<=1.50 | main grid gA<=1.0):')
for ts in taus:
    sub = [r for r in rows if r['trans_share'] == ts]
    mx = max(sub, key=lambda r: r['kappa_star'])
    mxm = max([r for r in sub if r['gA'] <= 1.0], key=lambda r: r['kappa_star'])
    print('tau=%.2f  full %.4f at gA=%.3f | main %.4f at gA=%.3f' % (
        ts, mx['kappa_star'], mx['gA'], mxm['kappa_star'], mxm['gA']))
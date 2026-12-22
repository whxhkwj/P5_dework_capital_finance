# -*- coding: utf-8 -*-
"""V4 increment: numerical back-source for manuscript L438.

Scenario stated in L438: tau=0.50, kappa=0.50, trough coverage Omega_min across the
speed grid. The manuscript reports "a low of 1.002 near g_A=0.90". This script:
  - evaluates the quoted coarse speeds;
 - runs a 0.002-step fine grid over 0.860-0.930;
  - locates the local trough and the off-grid speed whose Omega rounds to 1.002.

Writes outputs/p4_L438_backsource.csv.
"""
import os, csv, importlib.util, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'outputs'); os.makedirs(OUT, exist_ok=True)

spec = importlib.util.spec_from_file_location('m', os.path.join(HERE, 'china_macro_model_p4.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


def run(g):
    return m.simulate_china(m.ChinaParams(tau=0.15, chi_endog=False, gA=g, trans_share=0.50,
                                          ration_finance=True, approp_rate=0.50))


coarse = [0.10, 0.30, 0.50, 0.88, 0.886, 0.890, 0.892, 0.90, 0.92, 1.00, 1.50]
rows = []
for g in coarse:
    r = run(g)
    rows.append(dict(grid='coarse', gA=g, omega_min=round(float(r['omega_min']), 4),
                     omega_min_t=int(r['omega_min_t']), minC=round(float(r['minC']), 4),
                     note='quoted in manuscript'))

fine = np.round(np.arange(0.860, 0.9305, 0.002), 3)
for g in fine:
    r = run(float(g))
    rows.append(dict(grid='fine_0.002', gA=float(g), omega_min=round(float(r['omega_min']), 4),
                     omega_min_t=int(r['omega_min_t']), minC=round(float(r['minC']), 4), note=''))

# local trough on the fine grid
fine_rows = [r for r in rows if r['grid'] == 'fine_0.002']
trough = min(fine_rows, key=lambda r: r['omega_min'])
# off-grid speed whose Omega rounds to 1.002 at 3 dp
near = [r for r in fine_rows if round(r['omega_min'], 3) == 1.002]
print('local trough: gA=%.3f Omega_min=%.4f (t=%d)' % (trough['gA'], trough['omega_min'], trough['omega_min_t']))
for r in near:
    print('rounds to 1.002: gA=%.3f Omega_min=%.4f' % (r['gA'], r['omega_min']))
for g in (0.88, 0.886, 0.890, 0.892, 0.90):
    r = next(x for x in rows if abs(x['gA'] - g) < 1e-9)
    print('gA=%.3f Omega_min=%.4f' % (g, r['omega_min']))

with open(os.path.join(OUT, 'p4_L438_backsource.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['grid','gA','omega_min','omega_min_t','minC','note'])
    w.writeheader(); w.writerows(rows)
print('rows=%d written' % len(rows))

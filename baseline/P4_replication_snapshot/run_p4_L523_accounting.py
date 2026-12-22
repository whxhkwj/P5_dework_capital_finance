# -*- coding: utf-8 -*-
"""V4 increment: L523 accounting-caliber gaps, recomputed from the frozen e9 CSV.

Pairing bases (kappa_star in percentage points):
  cross_grossYtot_vs_headlineNetY : gross bill on Y^tot  minus  net bill on Y (headline)
  same_base_gross_minus_net_Ytot  : gross bill minus net bill, both on Y^tot
  same_base_gross_minus_net_Y      : gross bill minus net bill, both on Y

Envelope rows (18 speeds, tau=.50) are reported separately:
  gross_bill_Ytot 0.5408, gross_bill_Y 0.5664, net_bill_Y (headline) 0.5122.
"""
import csv, os

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, 'outputs', 'p4_e9_accounting_robustness.csv')
OUT = os.path.join(HERE, 'outputs'); os.makedirs(OUT, exist_ok=True)

rows = list(csv.DictReader(open(REF)))
sel = [r for r in rows if r['kind'] == 'selected_speed']
by = {(r['gA'], r['variant']): r['kappa_star'] for r in sel}
GA = sorted({r['gA'] for r in sel}, key=float)

out = []
for g in GA:
    gYtot = float(by[(g, 'gross_bill_Ytot')]); gY = float(by[(g, 'gross_bill_Y')])
    nYtot = float(by[(g, 'net_bill_Ytot')]); nY = float(by[(g, 'net_bill_Y')])
    out.append(dict(
        gA=g,
        gross_Ytot=round(gYtot, 4), gross_Y=round(gY, 4),
        net_Ytot=round(nYtot, 4), net_Y_headline=round(nY, 4),
        cross_grossYtot_minus_headlineNetY_pp=round(100*(gYtot-nY), 2),
        samebase_gross_minus_net_Ytot_pp=round(100*(gYtot-nYtot), 2),
        samebase_gross_minus_net_Y_pp=round(100*(gY-nY), 2)))

def rng(key):
    vals = [float(r[key]) for r in out]
    return min(vals), max(vals)

for key, label in [
    ('cross_grossYtot_minus_headlineNetY_pp', 'cross-base gross Ytot vs headline net Y'),
    ('samebase_gross_minus_net_Ytot_pp', 'same-base gross-net Ytot'),
    ('samebase_gross_minus_net_Y_pp', 'same-base gross-net Y')]:
    lo, hi = rng(key)
    print('%s: %.2f - %.2f pp' % (label, lo, hi))

env = {r['variant']: r['kappa_star'] for r in rows if r['kind'].startswith('envelope')}
print('envelope: gross Ytot=%s gross Y=%s net Y(headline)=%s' % (
    env['gross_bill_Ytot'], env['gross_bill_Y'], env['net_bill_Y']))

with open(os.path.join(OUT, 'p4_L523_accounting_gaps.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
print('rows=%d written' % len(out))

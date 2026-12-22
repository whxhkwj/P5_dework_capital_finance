"""P4 E4：敏感性扫描（Plan A 净成本覆盖口径）
E4：κ*(gA,τ) 对 φ（phi_base / resp）、sCap、wW、dCap、phi_max 的敏感性。
口径 tau=.15, chi_endog=False, ration_finance=True；判据 phase2_success（Plan A：Ω=κY/B_net≥1 + 地板 + 无 debt/social）。
输出 outputs/p4_e4_sensitivity.csv
"""
import csv, os, importlib.util, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('m', os.path.join(HERE, 'china_macro_model_p4.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


def run(g, ts, k, **kw):
    p = m.ChinaParams(tau=0.15, chi_endog=False, gA=g, trans_share=ts,
                      ration_finance=True, approp_rate=k, **kw)
    return m.simulate_china(p)


def ok(r):
    return bool(r['phase2_success'])


def kstar(g, ts, **kw):
    lo, hi = 0.0, 1.0
    if not ok(run(g, ts, hi, **kw)):
        return np.nan, None
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        if ok(run(g, ts, mid, **kw)): hi = mid
        else: lo = mid
    return hi, run(g, ts, hi, **kw)


rows = []


def add(block, param, val, g, ts, **kw):
    k, r = kstar(g, ts, **kw)
    rows.append(dict(block=block, param=param, value=val, gA=g, trans_share=ts,
                     kappa_star=round(float(k), 4) if k == k else '',
                     minC_at_star=round(float(r['minC']), 4) if r else '',
                     omega_min=round(float(r['omega_min']), 4) if r else '',
                     Cend_at_star=round(float(r['C'][-1]), 4) if r else ''))


GA = (0.145, 0.30, 0.60)
# A1: phi_base
for v in (0.10, 0.15, 0.20):
    for g in GA:
        for ts in (0.5, 1.0):
            add('phi_base', 'phi_base', v, g, ts, phi_base=v)
# A2: resp
for v in (0.25, 0.50, 0.75):
    for g in GA:
        for ts in (0.5, 1.0):
            add('resp', 'resp', v, g, ts, resp=v)
# B: sCap
for v in (0.06, 0.12, 0.18, 0.25):
    for g in GA:
        for ts in (0.0, 0.5):
            add('sCap', 'sCap', v, g, ts, sCap=v)
# C: wW
for v in (0.80, 0.85, 0.95):
    for g in GA:
        for ts in (0.0, 0.5):
            add('wW', 'wW', v, g, ts, wW=v)
# D: dCap
for v in (0.70, 0.73, 0.78):
    for g in GA:
        add('dCap', 'dCap', v, g, 0.5, dCap=v)
# E: phi_max
for v in (0.50, 0.65, 0.80):
    for g in GA:
        for ts in (0.5, 1.0):
            add('phi_max', 'phi_max', v, g, ts, phi_max=v)

with open(os.path.join(HERE, 'outputs', 'p4_e4_sensitivity.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

print('=== E4 kappa* sensitivity (gA, ts) ===')
for block in ('phi_base', 'resp', 'phi_max', 'sCap', 'wW', 'dCap'):
    rr = [d for d in rows if d['block'] == block]
    print('--', block)
    vals = sorted(set(d['value'] for d in rr))
    for g in ('0.145', '0.3', '0.6'):
        for ts in (0.0, 0.5, 1.0):
            sub = [d for d in rr if str(d['gA']) == g and d['trans_share'] == ts]
            if not sub: continue
            print('  gA=%-5s ts=%.1f ' % (g, ts) + ' '.join(
                '%s=%s(minC %s)' % (d['value'], d['kappa_star'], d['minC_at_star']) for d in sub))
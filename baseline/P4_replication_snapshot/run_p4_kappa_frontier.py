"""P4 E3：可征用比例临界面 kappa*(gA, trans_share)（Plan A 净成本覆盖口径）
口径：tau=0.15, chi_endog=False；ration_finance=True（配给预算进一般预算）。
判据：phase2_success（Plan A：Ω_t=κ·Y_t/B_net_t 全程≥1、消费地板≥0.30、无 debt/social 崩）。
输出 outputs/p4_e3_kappa_surface.csv（含临界点 ES/EW/transfers，用于 Table 5 与 Table 6）
"""
import csv, os, importlib.util, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('m', os.path.join(HERE, 'china_macro_model_p4.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


def run(g, ts, k):
    p = m.ChinaParams(tau=0.15, chi_endog=False, gA=g, trans_share=ts,
                      ration_finance=True, approp_rate=k)
    return m.simulate_china(p)


def ok(r):
    return bool(r['phase2_success'])


def kstar(g, ts):
    lo, hi = 0.0, 1.0
    if not ok(run(g, ts, hi)):
        return np.nan, None
    for _ in range(20):
        mid = 0.5 * (lo + hi)
        if ok(run(g, ts, mid)): hi = mid
        else: lo = mid
    r = run(g, ts, hi)
    return hi, r


GA_MAIN = (0.10, 0.145, 0.20, 0.30, 0.40, 0.50, 0.60, 0.80, 1.00)
TAUS = (0.0, 0.25, 0.50, 0.75, 1.0)
rows = []
for g in GA_MAIN:
    for ts in TAUS:
        k, r = kstar(g, ts)
        rows.append(dict(gA=g, trans_share=ts, kappa_star=round(float(k), 4) if k == k else np.nan,
                         minC_at_star=round(float(r['minC']), 4) if r else np.nan,
                         omega_min=round(float(r['omega_min']), 4) if r else np.nan,
                         Cend_at_star=round(float(r['C'][-1]), 4) if r else np.nan,
                         ES_at_star=round(float(r['ES'][-1]), 4) if r else np.nan,
                         EW_at_star=round(float(r['EW'][-1]), 4) if r else np.nan,
                         tmrec_at_star=round(float(r['tm_recipients'][-1]), 4) if r else np.nan))
with open(os.path.join(HERE, 'outputs', 'p4_e3_kappa_surface.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

print('kappa*(gA, ts)  [Plan A net-cost coverage; lower is cheaper]')
print('gA      ts=0     ts=.25   ts=.50   ts=.75   ts=1.0   | best ts')
for g in GA_MAIN:
    rr = [d for d in rows if d['gA'] == g]
    vals = [d['kappa_star'] for d in rr]
    i = int(np.nanargmin(vals)) if any(v == v for v in vals) else -1
    print('%.3f  ' % g + '  '.join('%.4f' % v if v == v else '  nan ' for v in vals) + '   | ts=%.2f' % rr[i]['trans_share'])
print()
print('minC at kappa* (floor=0.30)')
for g in (0.10, 0.30, 0.60, 1.00):
    rr = [d for d in rows if d['gA'] == g]
    print('gA=%.2f: ' % g + '  '.join('ts=%.2f:%.3f' % (d['trans_share'], d['minC_at_star']) for d in rr))
print()
print('ENVELOPE over main grid gA<=1.0 (max kappa* per tau):')
for ts in TAUS:
    print('  tau=%.2f  %.4f' % (ts, max(d['kappa_star'] for d in rows if d['trans_share'] == ts)))
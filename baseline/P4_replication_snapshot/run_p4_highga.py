"""P4 E1：把配给预算接进一般预算后，高替代速度（gA）下的阶段二可行性（Plan A 净成本覆盖口径）。
两开关：(a) ration_finance 接/不接；(b) tax_capture_erosion 0/1。
另给 Plan A 口径下的最小可征用比例 approp*（approp 真金白银）。
判据：phase2_success（Plan A：Ω=κY/B_net≥1 + 消费地板 + 无 debt/social）。
"""
import csv, json, os, importlib.util, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('m', os.path.join(HERE, 'china_macro_model_p4.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

rows = []
GA = [0.10, 0.14, 0.145, 0.16, 0.20, 0.25, 0.30, 0.40, 0.50]
for er in (0.0, 1.0):
    for rf in (False, True):
        for g in GA:
            r = m.simulate_china(m.ChinaParams(
                tau=0.15, chi_endog=False, gA=g, trans_share=0.5, tax_capture_erosion=er,
                tax_replacement=0.0, ration_finance=rf, approp_rate=0.5))
            rows.append(dict(erosion=er, ration_finance=rf, gA=g,
                             outcome=r['outcome'], crash=r['crash_type'],
                             minC=round(float(r['minC']), 4),
                             sLmin10=round(float(np.min(r['sL'][1:10])), 4),
                             stress_peak=round(float(r['stress_peak']), 4),
                             omega_min=round(float(r['omega_min']), 4),
                             cov_actual_min=round(float(r['cov_actual_min']), 4),
                             debt_ratio_max=round(float(r['debt_ratio_max']), 4),
                             h_debt_ratio_max=round(float(r['h_debt_ratio_max']), 4),
                             phase2_success=bool(r['phase2_success'])))

with open(os.path.join(HERE, 'outputs', 'p4_e1_highga_finance.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)


def approp_star(g, ts):
    lo, hi = 0.0, 1.0
    for _ in range(20):
        mid = 0.5 * (lo + hi)
        r = m.simulate_china(m.ChinaParams(tau=0.15, chi_endog=False, gA=g, trans_share=ts,
                                           ration_finance=True, approp_rate=mid))
        if r['phase2_success']: hi = mid
        else: lo = mid
    return 0.5 * (lo + hi)


d2 = []
for g in (0.10, 0.145, 0.16, 0.20, 0.30):
    for ts in (0.0, 0.25, 0.5, 0.75, 1.0):
        d2.append(dict(gA=g, trans_share=ts, approp_star=round(approp_star(g, ts), 4)))
with open(os.path.join(HERE, 'outputs', 'p4_e2_approp_star_finance.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(d2[0].keys())); w.writeheader(); w.writerows(d2)

for r in rows:
    print('er=%d rf=%-5s gA=%.3f %-9s %-10s minC=%.3f sL10=%.3f om=%.2f cov=%.2f Bmax=%.2f p2=%s' % (
        r['erosion'], str(r['ration_finance']), r['gA'], r['outcome'], r['crash'],
        r['minC'], r['sLmin10'], r['omega_min'], r['cov_actual_min'], r['debt_ratio_max'], r['phase2_success']))
print('--- approp* (ration_finance=True, Plan A success) ---')
for g in (0.10, 0.145, 0.16, 0.20, 0.30):
    print('gA=%.3f ' % g + ' '.join('ts=%.2f:%.4f' % (d['trans_share'], d['approp_star'])
                                    for d in d2 if d['gA'] == g))
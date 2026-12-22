"""P4 v4.4 boundary diagnostics (no model/parameter change).

Writes outputs/p4_v44_diagnostics.csv with three groups already reported in R7:
1. the six infeasible corner points of the sensitivity grid (rho=0.25 and
   phi_max=0.50, at gA=0.145/0.30/0.60 with tau=1, evaluated at kappa=1);
2. the fine-grid critical shares kappa*(0.70,0.50) and kappa*(0.80,0.50);
3. the M1 early-gate knife-edge (gA=0.1487 vs 0.1488, nine-period min sL).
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


FIELDS = ['kind', 'block', 'param', 'value', 'gA', 'trans_share', 'eval_kappa',
          'kappa_star', 'minC', 'omega_min', 'Cend', 'sLmin9', 'phase2_success',
          'baseline_outcome', 'note']
rows = []

# 1) Six infeasible corners of E4 (pure transfers, kappa=1)
for block, param in (('resp', 'resp'), ('phi_max', 'phi_max')):
    val = 0.25 if block == 'resp' else 0.50
    for g in (0.145, 0.30, 0.60):
        r = run(g, 1.0, 1.0, **{param: val})
        rows.append(dict(kind='e4_infeasible_corner', block=block, param=param,
                         value=val, gA=f'{g:.3f}', trans_share='1.0', eval_kappa='1.0',
                         kappa_star='', minC=f"{float(r['minC']):.4f}",
                         omega_min=f"{float(r['omega_min']):.4f}",
                         Cend=f"{float(r['C'][-1]):.4f}", sLmin9='',
                         phase2_success=str(ok(r)).lower(),
                         baseline_outcome=str(r['outcome']),
                         note='not feasible at kappa=1.0'))

# 2) Two fine-grid kappa* points used in the R7 numerical verification
for g in (0.70, 0.80):
    k, r = kstar(g, 0.5)
    rows.append(dict(kind='fine_grid_kstar', block='frontier', param='gA',
                     value=f'{g:.2f}', gA=f'{g:.2f}', trans_share='0.5', eval_kappa='',
                     kappa_star=f'{float(k):.4f}', minC=f"{float(r['minC']):.4f}",
                     omega_min=f"{float(r['omega_min']):.4f}",
                     Cend=f"{float(r['C'][-1]):.4f}", sLmin9='',
                     phase2_success=str(ok(r)).lower(),
                     baseline_outcome=str(r['outcome']),
                     note='18-iteration bisection at tau=0.50'))

# 3) M1 early-employment gate: nine-period minimum employment share
for g in (0.1487, 0.1488):
    r = run(g, 0.0, 0.50)
    rows.append(dict(kind='m1_gate', block='M1_ce', param='gA',
                     value=f'{g:.4f}', gA=f'{g:.4f}', trans_share='0.0', eval_kappa='0.5',
                     kappa_star='', minC=f"{float(r['minC']):.4f}",
                     omega_min=f"{float(r['omega_min']):.4f}",
                     Cend=f"{float(r['C'][-1]):.4f}",
                     sLmin9=f"{float(np.min(r['sL'][1:10])):.4f}",
                     phase2_success=str(ok(r)).lower(),
                     baseline_outcome=str(r['outcome']),
                     note='nine-period minimum employment share'))

out = os.path.join(HERE, 'outputs', 'p4_v44_diagnostics.csv')
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
print(f'wrote {len(rows)} rows to {out}')
for d in rows:
    print(d['kind'], d['block'], d['value'], d['gA'],
          'kappa*=' + (d['kappa_star'] or '-'), 'minC=' + d['minC'],
          'omega=' + d['omega_min'], 'sLmin9=' + (d['sLmin9'] or '-'),
          d['phase2_success'], d['baseline_outcome'])

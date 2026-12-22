# -*- coding: utf-8 -*-
"""汇总前沿/失败统计、绘图、角点与极限检查；读 outputs/{A,B,C}_grid.csv。"""
import csv
import json
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
from grids import run_one  # noqa: E402

OUT = os.path.join(BASE, 'outputs')
FIG = os.path.join(BASE, 'figs')
LOG = os.path.join(BASE, 'logs')
os.makedirs(FIG, exist_ok=True)
os.makedirs(LOG, exist_ok=True)

GATE_ORDER = ['none', 'omega', 'econ', 'debt', 'social', 'ledger', 'crash']


def f(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else math.nan
    except Exception:
        return math.nan


def load(route_file):
    with open(os.path.join(OUT, route_file), encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


rows = load('A_grid.csv') + load('B_grid.csv') + load('C_grid.csv')
for r in rows:
    for k in ('Omega_min', 'minC', 'ledger_gap_max', 'A_end_over_GDP',
              'B_end_over_GDP', 'tau_K', 'theta', 'kappa', 'mu_TM', 'phi_max',
              'univ_rate'):
        r[k] = f(r[k])


# ---------------------------------------------------------------------------
# 1. 失败/门控汇总
# ---------------------------------------------------------------------------
fail_path = os.path.join(OUT, 'failure_summary.csv')
with open(fail_path, 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh)
    w.writerow(['route', 'transfer_design', 'binding_gate', 'n_runs', 'n_pass'])
    agg = {}
    for r in rows:
        key = (r['route'], r['transfer_design'], r['binding_gate'])
        agg.setdefault(key, [0, 0])
        agg[key][0] += 1
        agg[key][1] += int(r['phase2_success'] == 'True')
    for (rt, des, gate), (n, n_pass) in sorted(agg.items()):
        w.writerow([rt, des, gate, n, n_pass])

# ---------------------------------------------------------------------------
# 2. 前沿汇总：每切片最小通过参数
# ---------------------------------------------------------------------------
def claim_share(tau, theta):
    return tau + theta * (1.0 - tau)


frontier = []
slices = {}
for r in rows:
    key = (r['route'], r['gA'], r['transfer_design'], r['mu_TM'],
           r['phi_max'], r['univ_rate'])
    slices.setdefault(key, []).append(r)

for (rt, gA, des, mu, phi_max, ur), sub in sorted(slices.items()):
    pas = [r for r in sub if r['phase2_success'] == 'True']
    n_pass = len(pas)
    if rt == 'A':
        if pas:
            b = min(pas, key=lambda r: r['kappa'])
            frontier.append(dict(route=rt, gA=gA, transfer_design=des, mu_TM=mu,
                                 phi_max=phi_max, univ_rate=ur, n_runs=len(sub),
                                 n_pass=n_pass, min_pass_param=b['kappa'],
                                 min_pass_tau='', min_pass_theta='',
                                 min_pass_claim=b['kappa'],
                                 Omega_min_at_frontier=b['Omega_min'],
                                 minC_at_frontier=b['minC'],
                                 frontier_gate=b['binding_gate']))
        else:
            last = max(sub, key=lambda r: r['kappa'])
            frontier.append(dict(route=rt, gA=gA, transfer_design=des, mu_TM=mu,
                                 phi_max=phi_max, univ_rate=ur, n_runs=len(sub),
                                 n_pass=0, min_pass_param='NONE',
                                 min_pass_tau='', min_pass_theta='',
                                 min_pass_claim='',
                                 Omega_min_at_frontier=last['Omega_min'],
                                 minC_at_frontier=last['minC'],
                                 frontier_gate=last['binding_gate']))
    elif rt == 'B':
        if pas:
            b = min(pas, key=lambda r: r['tau_K'])
            frontier.append(dict(route=rt, gA=gA, transfer_design=des, mu_TM=mu,
                                 phi_max=phi_max, univ_rate=ur, n_runs=len(sub),
                                 n_pass=n_pass, min_pass_param=b['tau_K'],
                                 min_pass_tau=b['tau_K'], min_pass_theta=0.0,
                                 min_pass_claim=b['tau_K'],
                                 Omega_min_at_frontier=b['Omega_min'],
                                 minC_at_frontier=b['minC'],
                                 frontier_gate=b['binding_gate']))
        else:
            last = max(sub, key=lambda r: r['tau_K'])
            frontier.append(dict(route=rt, gA=gA, transfer_design=des, mu_TM=mu,
                                 phi_max=phi_max, univ_rate=ur, n_runs=len(sub),
                                 n_pass=0, min_pass_param='NONE',
                                 min_pass_tau='', min_pass_theta='',
                                 min_pass_claim='',
                                 Omega_min_at_frontier=last['Omega_min'],
                                 minC_at_frontier=last['minC'],
                                 frontier_gate=last['binding_gate']))
    else:  # C
        if pas:
            b = min(pas, key=lambda r: claim_share(r['tau_K'], r['theta']))
            s = claim_share(b['tau_K'], b['theta'])
            frontier.append(dict(route=rt, gA=gA, transfer_design=des, mu_TM=mu,
                                 phi_max=phi_max, univ_rate=ur, n_runs=len(sub),
                                 n_pass=n_pass, min_pass_param=round(s, 4),
                                 min_pass_tau=b['tau_K'], min_pass_theta=b['theta'],
                                 min_pass_claim=round(s, 4),
                                 Omega_min_at_frontier=b['Omega_min'],
                                 minC_at_frontier=b['minC'],
                                 frontier_gate=b['binding_gate']))
        else:
            last = max(sub, key=lambda r: claim_share(r['tau_K'], r['theta']))
            frontier.append(dict(route=rt, gA=gA, transfer_design=des, mu_TM=mu,
                                 phi_max=phi_max, univ_rate=ur, n_runs=len(sub),
                                 n_pass=0, min_pass_param='NONE',
                                 min_pass_tau='', min_pass_theta='',
                                 min_pass_claim='',
                                 Omega_min_at_frontier=last['Omega_min'],
                                 minC_at_frontier=last['minC'],
                                 frontier_gate=last['binding_gate']))

with open(os.path.join(OUT, 'frontier_summary.csv'), 'w', newline='',
          encoding='utf-8') as fh:
    cols = ['route', 'gA', 'transfer_design', 'mu_TM', 'phi_max', 'univ_rate',
            'n_runs', 'n_pass', 'min_pass_param', 'min_pass_tau',
            'min_pass_theta', 'min_pass_claim', 'Omega_min_at_frontier',
            'minC_at_frontier', 'frontier_gate']
    w = csv.DictWriter(fh, fieldnames=cols)
    w.writeheader()
    for d in frontier:
        w.writerow(d)

# ---------------------------------------------------------------------------
# 3. 连续二分：基准切片（existing, mu=0.5, phi=0.65）的 κ*/τ*
# ---------------------------------------------------------------------------
def bisect_pass(route, param, gA, lo=0.0, hi=1.0, it=24, **fixed):
    """在固定切片上二分最小通过参数；返回 (x, pass_lo, pass_hi)。"""
    def ok(x):
        kw = dict(fixed)
        if route == 'A':
            kw['kappa'] = x
        elif route == 'B':
            kw['tau_K'] = x
        r = run_one(route, gA=gA, **kw)
        succ = r['phase2_success']
        return succ is True or succ == 'True'

    if not ok(hi):
        return None, ok(lo), False
    if ok(lo):
        return lo, True, True
    a, b = lo, hi
    for _ in range(it):
        m = 0.5 * (a + b)
        if ok(m):
            b = m
        else:
            a = m
    return 0.5 * (a + b), False, True


bisect = {}
for gA in [0.10, 0.145, 0.30, 0.60, 1.00, 1.50]:
    kw = dict(mu_TM=0.50, phi_max=0.65, transfer_design='existing',
              univ_rate=0.30)
    k, _, _ = bisect_pass('A', 'kappa', gA,
                           financing_mode='kappa', tau_K=0.15, **kw)
    t, _, _ = bisect_pass('B', 'tau_K', gA, financing_mode='tax',
                          theta=0.0, **kw)
    bisect[str(gA)] = dict(kappa_star=k, tau_star=t)

# C 基准切片：税为主(theta=0)、股权为主(tau=0)、最小主张
c_bisect = {}
for gA in [0.145, 0.30, 0.60, 1.00, 1.50]:
    kw = dict(mu_TM=0.50, phi_max=0.65, transfer_design='existing',
              univ_rate=0.30, financing_mode='equity')
    # 税为主：theta=0，二分 tau
    def ok_tau(tau, theta):
        r = run_one('C', gA=gA, tau_K=tau, theta=theta, **kw)
        return r['phase2_success'] == 'True'
    # 网格上取最小主张（C 前沿二维，二分仅用于单臂）
    sub = [r for r in rows if r['route'] == 'C' and r['gA'] == str(gA)
           and r['transfer_design'] == 'existing' and r['mu_TM'] == 0.5]
    pas = [r for r in sub if r['phase2_success'] == 'True']
    if pas:
        b = min(pas, key=lambda r: claim_share(r['tau_K'], r['theta']))
        c_bisect[str(gA)] = dict(
            min_claim=round(claim_share(b['tau_K'], b['theta']), 4),
            min_tau=b['tau_K'], min_theta=b['theta'],
            tau_only=min((r['tau_K'] for r in pas if r['theta'] == 0.0),
                         default=None),
            theta_only=min((r['theta'] for r in pas if r['tau_K'] == 0.0),
                           default=None))
    else:
        c_bisect[str(gA)] = None

# ---------------------------------------------------------------------------
# 4. 角点与极限记录（C + B 100% 税）
# ---------------------------------------------------------------------------
def get(route, gA, tau, theta, mu=0.5, des='existing', kappa=0.0):
    for r in rows:
        if (r['route'] == route and str(r['gA']) == str(gA)
                and abs(r['tau_K'] - tau) < 1e-9
                and abs(r['theta'] - theta) < 1e-9
                and abs(r['mu_TM'] - mu) < 1e-9
                and r['transfer_design'] == des):
            return r
    return None

corners = []
for gA in [0.30, 1.00]:
    for tau, th in [(1.0, 1.0), (1.0, 0.0), (0.0, 1.0), (0.15, 1.0),
                    (0.0, 0.0)]:
        r = get('C', gA, tau, th)
        if r:
            corners.append(dict(route='C', gA=gA, tau_K=tau, theta=th,
                                phase2_success=r['phase2_success'],
                                Omega_min=r['Omega_min'], minC=r['minC'],
                                A_end_over_GDP=r['A_end_over_GDP'],
                                B_end_over_GDP=r['B_end_over_GDP'],
                                binding_gate=r['binding_gate']))

# B 100% 税极限（基线切片 existing, μ=.5, φ=.65；另附 φ=.5/.8 备注）
b_tau1 = []
for gA in [0.10, 0.145, 0.30, 0.60, 1.00, 1.50]:
    for phi in [0.50, 0.65, 0.80]:
        rr = [x for x in rows if x['route'] == 'B' and str(x['gA']) == str(gA)
              and abs(x['tau_K'] - 1.0) < 1e-9 and abs(x['theta']) < 1e-9
              and abs(x['mu_TM'] - 0.5) < 1e-9 and x['transfer_design'] == 'existing'
              and abs(x['phi_max'] - phi) < 1e-9]
        if rr:
            r = rr[0]
            b_tau1.append(dict(gA=gA, phi_max=phi,
                               phase2_success=r['phase2_success'],
                               Omega_min=r['Omega_min'], minC=r['minC'],
                               A_end_over_GDP=r['A_end_over_GDP'],
                               B_end_over_GDP=r['B_end_over_GDP'],
                               binding_gate=r['binding_gate']))

with open(os.path.join(OUT, '_frontier_extra.json'), 'w', encoding='utf-8') as fh:
    json.dump(dict(bisect=bisect, c_bisect=c_bisect, corners=corners,
                   b_tau1=b_tau1), fh, ensure_ascii=False, indent=2,
              default=str)

# ---------------------------------------------------------------------------
# 5. 图
# ---------------------------------------------------------------------------
GATE_CMAP = {'none': '#2ca02c', 'omega': '#1f77b4', 'econ': '#ff7f0e',
             'debt': '#d62728', 'social': '#9467bd', 'ledger': '#7f7f7f',
             'crash': '#000000'}

# --- Fig A: gA × kappa 前沿热力图（existing, mu=0.5, phi=0.65）---
gA_list = [0.10, 0.145, 0.30, 0.60, 1.00, 1.50]
kappa_list = [0.0, 0.25, 0.50, 0.75, 1.0]
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
Z = np.full((len(gA_list), len(kappa_list)), np.nan)
P = np.zeros((len(gA_list), len(kappa_list)))
for i, gA in enumerate(gA_list):
    for j, k in enumerate(kappa_list):
        rr = [x for x in rows if x['route'] == 'A' and str(x['gA']) == str(gA)
              and abs(x['kappa'] - k) < 1e-9 and x['mu_TM'] == 0.5
              and x['phi_max'] == 0.65 and x['transfer_design'] == 'existing'][0]
        Z[i, j] = rr['Omega_min']
        P[i, j] = rr['phase2_success'] == 'True'
im = ax[0].imshow(Z, aspect='auto', origin='lower', cmap='viridis')
ax[0].set_xticks(range(len(kappa_list)), kappa_list)
ax[0].set_yticks(range(len(gA_list)), gA_list)
ax[0].set_xlabel('κ'); ax[0].set_ylabel('gA'); ax[0].set_title('A: Ω_min (κ, gA)')
for i in range(len(gA_list)):
    for j in range(len(kappa_list)):
        ax[0].text(j, i, '%.2f' % Z[i, j], ha='center', va='center',
                   color='white', fontsize=8)
ax[1].imshow(P, aspect='auto', origin='lower', cmap='Greens', vmin=0, vmax=1)
ax[1].set_xticks(range(len(kappa_list)), kappa_list)
ax[1].set_yticks(range(len(gA_list)), gA_list)
ax[1].set_xlabel('κ'); ax[1].set_title('A: phase2_success')
for i in range(len(gA_list)):
    for j in range(len(kappa_list)):
        ax[1].text(j, i, '✓' if P[i, j] else '×', ha='center', va='center',
                   color='black', fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'A_frontier_heatmap.png'), dpi=150)
plt.close(fig)

# --- Fig B: τ*(gA) 前沿 + Ω/claim 曲线 ---
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
tau_list = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
for gA in gA_list:
    ys = []
    for t in tau_list:
        r = get('B', gA, t, 0.0)
        ys.append(r['Omega_min'] if r else np.nan)
    ax[0].plot(tau_list, ys, marker='o', label='gA=%g' % gA)
ax[0].axhline(1.0, color='k', ls='--', lw=1)
ax[0].set_xlabel('τ^K'); ax[0].set_ylabel('Ω_min')
ax[0].set_title('B: Ω_min vs τ^K (existing, μ=.5, φ=.65)')
ax[0].legend(fontsize=7)
# 前沿点
tstar = []
for gA in gA_list:
    fr = [d for d in frontier if d['route'] == 'B' and str(d['gA']) == str(gA)
          and d['transfer_design'] == 'existing' and d['mu_TM'] == 0.5
          and d['phi_max'] == 0.65]
    tstar.append(fr[0]['min_pass_param'] if fr and fr[0]['min_pass_param'] != 'NONE' else np.nan)
ax[1].plot(gA_list, tstar, marker='s', color='#d62728')
ax[1].set_xlabel('gA'); ax[1].set_ylabel('τ* (min pass)')
ax[1].set_title('B: 最小通过税率 τ*(gA)')
ax[1].set_ylim(0, 1.05)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'B_frontier.png'), dpi=150)
plt.close(fig)

# --- Fig C: (τ, θ) 可行前沿热力图（gA=0.30, 1.00）---
tau_C = [0.0, 0.15, 0.30, 0.50, 0.70, 1.0]
theta_C = [0.0, 0.15, 0.30, 0.50, 0.75, 1.0]
fig, ax = plt.subplots(1, 2, figsize=(11, 4.4))
for k, gA in enumerate([0.30, 1.00]):
    Pm = np.zeros((len(theta_C), len(tau_C)))
    Om = np.full((len(theta_C), len(tau_C)), np.nan)
    for i, th in enumerate(theta_C):
        for j, t in enumerate(tau_C):
            rr = [x for x in rows if x['route'] == 'C' and str(x['gA']) == str(gA)
                  and abs(x['tau_K'] - t) < 1e-9 and abs(x['theta'] - th) < 1e-9
                  and x['mu_TM'] == 0.5 and x['transfer_design'] == 'existing']
            if rr:
                Pm[i, j] = rr[0]['phase2_success'] == 'True'
                Om[i, j] = rr[0]['Omega_min']
    ax[k].imshow(Pm, origin='lower', cmap='Greens', vmin=0, vmax=1,
                 aspect='auto')
    ax[k].set_xticks(range(len(tau_C)), tau_C)
    ax[k].set_yticks(range(len(theta_C)), theta_C)
    ax[k].set_xlabel('τ^K'); ax[k].set_ylabel('θ')
    ax[k].set_title('C feasible region, gA=%g' % gA)
    for i in range(len(theta_C)):
        for j in range(len(tau_C)):
            ax[k].text(j, i, '✓' if Pm[i, j] else '×', ha='center',
                       va='center', fontsize=9)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'C_frontier_heatmap.png'), dpi=150)
plt.close(fig)

# --- Fig 4: 失败门控地图（按 route × design 堆叠）---
fig, ax = plt.subplots(figsize=(9, 4.5))
keys = sorted({(r['route'], r['transfer_design']) for r in rows})
y = np.arange(len(keys))
left = np.zeros(len(keys))
for gate in GATE_ORDER:
    vals = []
    for rt, des in keys:
        vals.append(sum(1 for r in rows if r['route'] == rt
                        and r['transfer_design'] == des
                        and r['binding_gate'] == gate))
    ax.barh(y, vals, left=left, color=GATE_CMAP[gate], label=gate)
    left += np.array(vals)
ax.set_yticks(y, ['%s/%s' % k for k in keys])
ax.set_xlabel('runs')
ax.set_title('Failure gate map (A/B/C × existing/universal)')
ax.legend(fontsize=7, ncol=7, loc='lower right')
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'failure_gate_map.png'), dpi=150)
plt.close(fig)

print('summaries + figs written')
print(json.dumps(dict(frontier=len(frontier), corners=len(corners),
                      b_tau1=len(b_tau1)), ensure_ascii=False))

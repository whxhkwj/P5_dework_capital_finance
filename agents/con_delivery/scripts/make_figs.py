# -*- coding: utf-8 -*-
"""P5 con_delivery: figures from constraint_grid.csv."""
import os
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
AGENT = os.path.dirname(HERE)
OUT = os.path.join(AGENT, 'outputs')
FIG = os.path.join(AGENT, 'figs')
os.makedirs(FIG, exist_ok=True)

df = pd.read_csv(os.path.join(OUT, 'constraint_grid.csv'))
ROUTES = ['A', 'B', 'C']
COL = {'A': '#1f77b4', 'B': '#2ca02c', 'C': '#d62728'}
GATE_COL = {'none': '#2ca02c', 'omega': '#1f77b4', 'econ': '#ff7f0e',
            'debt': '#9467bd', 'social': '#8c564b', 'ledger': '#7f7f7f'}

# ---------------------------------------------------------------------------
# Fig 1: minC vs single-factor constraint params (anchors)
sf_specs = [
    ('sf_mu', 'mu_TM', 'mu_TM'),
    ('sf_phi', 'phi_max', 'phi_max'),
    ('sf_resp', 'resp', 'resp'),
    ('sf_leak', 'transfer_leakage', 'leakage'),
    ('sf_omit', 'coverage_omit', 'coverage_omit'),
    ('sf_univ', 'univ_rate', 'univ_rate'),
]
fig, axes = plt.subplots(2, 3, figsize=(13, 7.5))
for ax, (ph, xcol, xlab) in zip(axes.flat, sf_specs):
    s = df[df.phase == ph]
    for r in ROUTES:
        sr = s[s.route == r].sort_values(xcol)
        ax.plot(sr[xcol], sr['minC'], marker='o', color=COL[r], label=r)
    ax.axhline(0.30, color='red', ls='--', lw=1)
    ax.set_title(xlab)
    ax.set_xlabel(xlab)
    ax.set_ylabel('minC')
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
fig.suptitle('Consumption floor minC vs delivery constraints (route anchors)')
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'minC_vs_params.png'), dpi=150)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 2: repair boundary — minimal financing lever vs gA, baseline vs repair
fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))

# A: kappa
ax = axes[0]
for ph, mk in [('baseline', 'o'), ('repair', 's')]:
    b = df[(df.route == 'A') & (df.phase == ph)]
    p = b[b.phase2_success]
    yy = p.groupby('gA')['kappa'].min()
    ax.plot(yy.index, yy, marker=mk, label=ph)
ax.set_title('A (kappa): min κ passing')
ax.set_xlabel('gA'); ax.set_ylabel('min κ'); ax.legend(); ax.grid(alpha=0.3)

# B: tau_K
ax = axes[1]
for ph, mk in [('baseline', 'o'), ('repair', 's')]:
    b = df[(df.route == 'B') & (df.phase == ph)]
    p = b[b.phase2_success]
    yy = p.groupby('gA')['tau_K'].min()
    ax.plot(yy.index, yy, marker=mk, label=ph)
ax.set_title('B (tax): min τ^K passing')
ax.set_xlabel('gA'); ax.set_ylabel('min τ^K'); ax.legend(); ax.grid(alpha=0.3)

# C: theta envelope
ax = axes[2]
for ph, mk in [('baseline', 'o'), ('repair', 's')]:
    b = df[(df.route == 'C') & (df.phase == ph)]
    p = b[b.phase2_success]
    yy = p.groupby('gA')['theta'].min()
    ax.plot(yy.index, yy, marker=mk, label=ph)
ax.set_title('C (equity): min θ passing (envelope)')
ax.set_xlabel('gA'); ax.set_ylabel('min θ'); ax.legend(); ax.grid(alpha=0.3)

fig.tight_layout()
fig.savefig(os.path.join(FIG, 'repair_boundary.png'), dpi=150)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 3: failure gate map (baseline, existing design)
fig, axes = plt.subplots(1, 3, figsize=(15, 4.8))

def gate_map(ax, route, xcol, xlab, ycol, ylab, grid_x, grid_y):
    b = df[(df.route == route) & (df.phase == 'baseline')]
    # worst gate per cell: precedence order
    order = ['omega', 'econ', 'debt', 'social', 'ledger', 'none']
    mat = np.full((len(grid_y), len(grid_x)), 'none', dtype=object)
    for i, y in enumerate(grid_y):
        for j, x in enumerate(grid_x):
            cell = b[(b[xcol] == x) & (b[ycol] == y)]
            if len(cell) == 0:
                continue
            gates = cell['binding_gate'].tolist()
            for g in order:
                if g in gates:
                    mat[i, j] = g
                    break
    for i, y in enumerate(grid_y):
        for j, x in enumerate(grid_x):
            ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1,
                                       facecolor=GATE_COL[mat[i, j]], edgecolor='white'))
    ax.set_xticks(range(len(grid_x))); ax.set_xticklabels([str(v) for v in grid_x])
    ax.set_yticks(range(len(grid_y))); ax.set_yticklabels([str(v) for v in grid_y])
    ax.set_xlabel(xlab); ax.set_ylabel(ylab)
    ax.set_title(route)

gate_map(axes[0], 'A', 'kappa', 'κ', 'gA', 'gA',
         [0, 0.25, 0.50, 0.75, 1.00], [0.10, 0.145, 0.30, 0.60, 1.00, 1.50])
gate_map(axes[1], 'B', 'tau_K', 'τ^K', 'gA', 'gA',
         [0, 0.25, 0.50, 0.75, 1.00], [0.10, 0.145, 0.30, 0.60, 1.00, 1.50])
gate_map(axes[2], 'C', 'theta', 'θ', 'tau_K', 'τ^K',
         [0, 0.15, 0.50, 0.75, 1.00], [0, 0.15, 0.50, 0.75, 1.00])

handles = [plt.Rectangle((0, 0), 1, 1, facecolor=GATE_COL[g]) for g in
           ['none', 'omega', 'econ', 'debt', 'social', 'ledger']]
fig.legend(handles, ['none (pass)', 'omega', 'econ (minC)', 'debt', 'social', 'ledger'],
           loc='lower center', ncol=6, fontsize=9)
fig.suptitle('Failure gate map — baseline existing transfer')
fig.tight_layout(rect=[0, 0.08, 1, 0.95])
fig.savefig(os.path.join(FIG, 'failure_gate_map.png'), dpi=150)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 4: stress peak / recipients vs coverage omit; minC vs leakage
fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
ax = axes[0]
s = df[df.phase == 'sf_omit']
for r in ROUTES:
    sr = s[s.route == r].sort_values('coverage_omit')
    ax.plot(sr['coverage_omit'], sr['stress_peak'], marker='o', color=COL[r], label=r)
ax.set_title('Stress peak vs coverage omit (anchor)')
ax.set_xlabel('coverage_omit'); ax.set_ylabel('stress_peak'); ax.legend(); ax.grid(alpha=0.3)

ax = axes[1]
lk = df[df.phase == 'leakage']
for mu in [0.30, 0.50, 0.80]:
    sm = lk[lk.mu_TM == mu]
    xx = sm.groupby('transfer_leakage')['minC'].median()
    ax.plot(xx.index, xx, marker='s', label='mu_TM=%.2f' % mu)
ax.axhline(0.30, color='red', ls='--', lw=1)
ax.set_title('median minC vs transfer leakage (leakage phase)')
ax.set_xlabel('transfer_leakage'); ax.set_ylabel('minC median'); ax.legend(); ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'stress_leakage.png'), dpi=150)
plt.close(fig)

print('figures written to', FIG)

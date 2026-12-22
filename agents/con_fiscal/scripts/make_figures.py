# -*- coding: utf-8 -*-
"""P5 con_fiscal: 生成约束网格图表（≥3 张）。"""
import os, csv, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'outputs'); FIG = os.path.join(ROOT, 'figs')
os.makedirs(FIG, exist_ok=True)

rows = list(csv.DictReader(open(os.path.join(OUT, 'constraint_grid.csv'), encoding='utf-8')))
NUM = ['gA','tau_K','theta','kappa','mu_TM','dCap','B_gov0','land0','landDecay',
       'softRatio','hCap','Omega_min','minC','B_end_over_GDP','B_max_over_GDP',
       'deficit_max','unfin_gap_max','h_debt_ratio_max']
for r in rows:
    for k in NUM:
        r[k] = float(r[k])
    r['phase2_success'] = r['phase2_success'] == 'True'
    r['debt_crash'] = r['debt_crash'] == 'True'
    r['social_crash'] = r['social_crash'] == 'True'

GATE_COLORS = {'none': '#2ca02c', 'omega': '#ff7f0e', 'econ': '#d62728',
               'debt': '#9467bd', 'social': '#7f7f7f', 'ledger': '#000000'}
GATE_ORDER = ['none', 'omega', 'econ', 'debt', 'social', 'ledger']

# ---------------------------------------------------------------------------
# Fig 1: 融资前沿 Ω / 赤字 / 债务率（mu=.50, gA=.30）
# ---------------------------------------------------------------------------
fig, axes = plt.subplots(2, 3, figsize=(13, 7.2), sharey='row')
route_key = {'A': ('kappa', 'κ (approp_rate)'), 'B': ('tau_K', 'τ^K'),
             'C': ('tau_K', 'τ^K (θ=0.50)')}
for j, route in enumerate('ABC'):
    key, xlab = route_key[route]
    ss = [r for r in rows if r['route'] == route and r['run_group'] == 'route_grid'
          and r['gA'] == 0.30 and r['mu_TM'] == 0.50]
    if route == 'C':
        ss = [r for r in ss if r['theta'] == 0.50]
    ss.sort(key=lambda r: r[key])
    x = [r[key] for r in ss]
    om = [r['Omega_min'] if np.isfinite(r['Omega_min']) else np.nan for r in ss]
    ax = axes[0, j]
    ax.plot(x, om, '-o', color='#1f77b4', label='Ω_min')
    ax.axhline(1.0, ls='--', color='k', lw=1, label='Ω=1 gate')
    for r in ss:
        if not r['phase2_success']:
            ax.plot(r[key], r['Omega_min'] if np.isfinite(r['Omega_min']) else np.nan,
                    'x', color='red', ms=8)
    ax.set_title(f'{route} route')
    ax.set_xlabel(xlab); ax.set_ylabel('Ω_min')
    ax.set_ylim(0, 2.8); ax.legend(fontsize=8); ax.grid(alpha=.3)

    ax2 = axes[1, j]
    defi = [r['deficit_max'] for r in ss]
    bmax = [r['B_max_over_GDP'] for r in ss]
    ax2.bar(x, defi, width=0.06, color='#ffbb78', label='deficit_max')
    ax2.plot(x, bmax, '-s', color='#9467bd', label='B/GDP max')
    ax2.axhline(0.73, ls=':', color='gray', lw=1)
    ax2.set_xlabel(xlab); ax2.set_ylabel('deficit / B·GDP')
    ax2.set_ylim(0, 0.9); ax2.legend(fontsize=8); ax2.grid(alpha=.3)
fig.suptitle('Fiscal/debt frontier: Ω coverage, deficit and debt ratio (gA=0.30, μ=0.50)')
fig.tight_layout(rect=[0, 0, 1, 0.96])
fig.savefig(os.path.join(FIG, 'fig1_frontier_debt_deficit.png'), dpi=150)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 2: dCap × B_gov0 敏感性（B/GDP 峰值 与 通过数）
# ---------------------------------------------------------------------------
dC = sorted({r['dCap'] for r in rows if r['run_group'] == 'dCap_B0'})
b0 = sorted({r['B_gov0'] for r in rows if r['run_group'] == 'dCap_B0'})
fig, axes = plt.subplots(2, 3, figsize=(12, 7.0))
for j, route in enumerate('ABC'):
    ss = [r for r in rows if r['route'] == route and r['run_group'] == 'dCap_B0']
    ZB = np.zeros((len(dC), len(b0))); ZP = np.zeros((len(dC), len(b0)))
    for i, dc in enumerate(dC):
        for k, b in enumerate(b0):
            x = [r for r in ss if r['dCap'] == dc and r['B_gov0'] == b]
            ZB[i, k] = np.mean([r['B_max_over_GDP'] for r in x])
            ZP[i, k] = sum(r['phase2_success'] for r in x)
    for row, Z, title, cmap, vmax in [(0, ZB, 'B/GDP max', 'Purples', 0.9),
                                       (1, ZP, 'pass count (/3)', 'Greens', 3)]:
        ax = axes[row, j]
        im = ax.imshow(Z, aspect='auto', cmap=cmap, vmin=0, vmax=vmax, origin='lower')
        ax.set_xticks(range(len(b0))); ax.set_xticklabels([f'{v:.3f}' for v in b0])
        ax.set_yticks(range(len(dC))); ax.set_yticklabels([f'{v:.2f}' for v in dC])
        ax.set_xlabel('B_gov0/GDP'); ax.set_ylabel('dCap')
        ax.set_title(f'{route}: {title}')
        for i in range(len(dC)):
            for k in range(len(b0)):
                ax.text(k, i, f'{Z[i,k]:.2f}' if row == 0 else f'{int(ZP[i,k])}',
                        ha='center', va='center', fontsize=8, color='black')
fig.suptitle('dCap × B_gov0 sensitivity (anchor financing, gA=0.30, μ=0.50)')
fig.tight_layout(rect=[0, 0, 1, 0.95])
fig.savefig(os.path.join(FIG, 'fig2_dCap_B0_sensitivity.png'), dpi=150)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 3: 失败门地图（gA × 融资参数）
# ---------------------------------------------------------------------------
fig, axes = plt.subplots(1, 3, figsize=(14, 4.6))
for j, route in enumerate('ABC'):
    ax = axes[j]
    rg = [r for r in rows if r['route'] == route and r['run_group'] == 'route_grid'
          and r['mu_TM'] == 0.50]
    if route == 'A':
        xs = sorted({r['kappa'] for r in rg}); ys = sorted({r['gA'] for r in rg})
        Z = np.full((len(ys), len(xs)), np.nan)
        for r in rg:
            i = ys.index(r['gA']); k = xs.index(r['kappa'])
            Z[i, k] = GATE_ORDER.index(r['binding_gate'])
        xlab = 'κ'
    elif route == 'B':
        xs = sorted({r['tau_K'] for r in rg}); ys = sorted({r['gA'] for r in rg})
        Z = np.full((len(ys), len(xs)), np.nan)
        for r in rg:
            i = ys.index(r['gA']); k = xs.index(r['tau_K'])
            Z[i, k] = GATE_ORDER.index(r['binding_gate'])
        xlab = 'τ^K'
    else:
        xs = sorted({r['tau_K'] for r in rg}); ys = sorted({r['theta'] for r in rg})
        Z = np.full((len(ys), len(xs)), np.nan)
        for r in rg:
            if r['gA'] == 0.30:
                i = ys.index(r['theta']); k = xs.index(r['tau_K'])
                Z[i, k] = GATE_ORDER.index(r['binding_gate'])
        xlab = 'τ^K'; ys = sorted({r['theta'] for r in rg})
    cmap = ListedColormap([GATE_COLORS[g] for g in GATE_ORDER])
    ax.imshow(Z, aspect='auto', cmap=cmap, vmin=0, vmax=len(GATE_ORDER) - 1, origin='lower')
    ax.set_xticks(range(len(xs))); ax.set_xticklabels([f'{v:.2f}' for v in xs])
    ax.set_yticks(range(len(ys))); ax.set_yticklabels([f'{v:.3g}' for v in ys])
    ax.set_xlabel(xlab)
    ax.set_ylabel('θ' if route == 'C' else 'gA')
    ax.set_title(f'{route} gate map')
# legend
handles = [plt.Line2D([0], [0], marker='s', ls='', color=GATE_COLORS[g],
                      label=g) for g in GATE_ORDER]
axes[-1].legend(handles=handles, loc='upper left', bbox_to_anchor=(1.02, 1), fontsize=8)
fig.suptitle('Binding-gate map (μ=0.50; C: τ^K × θ at gA=0.30)')
fig.tight_layout(rect=[0, 0, 0.9, 0.93])
fig.savefig(os.path.join(FIG, 'fig3_failure_gate_map.png'), dpi=150)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 4: 紧/基准/宽松三档组合 —— B/GDP 峰值与赤字
# ---------------------------------------------------------------------------
named = [r for r in rows if r['run_group'] == 'named']
bundles = ['tight', 'baseline', 'loose']
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
x = np.arange(len(bundles)); w = 0.25
for j, route in enumerate('ABC'):
    ss = [r for r in named if r['route'] == route]
    bmax = [np.mean([r['B_max_over_GDP'] for r in ss if r['combo_label'] == b]) for b in bundles]
    defi = [np.mean([r['deficit_max'] for r in ss if r['combo_label'] == b]) for b in bundles]
    axes[0].bar(x + (j - 1) * w, bmax, w, label=f'{route}')
    axes[1].bar(x + (j - 1) * w, defi, w, label=f'{route}')
axes[0].set_xticks(x); axes[0].set_xticklabels(bundles)
axes[0].set_ylabel('B/GDP max'); axes[0].set_title('Debt ratio peak by bundle')
axes[1].set_xticks(x); axes[1].set_xticklabels(bundles)
axes[1].set_ylabel('deficit_max'); axes[1].set_title('Deficit by bundle')
for ax in axes:
    ax.legend(); ax.grid(alpha=.3)
fig.suptitle('Tight / baseline / loose fiscal bundles (mean over weak/base/strong anchors)')
fig.tight_layout(rect=[0, 0, 1, 0.94])
fig.savefig(os.path.join(FIG, 'fig4_named_bundles.png'), dpi=150)
plt.close(fig)

print('figures written to', FIG)
for f in sorted(os.listdir(FIG)):
    print(' -', f)

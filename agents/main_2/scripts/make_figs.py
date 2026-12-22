# -*- coding: utf-8 -*-
"""P5 main_2 绘图：读取 outputs/*.csv，生成 figs/ 下至少 3 张图（150 dpi）。"""
import os, math
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'outputs')
FIG = os.path.join(ROOT, 'figs')
os.makedirs(FIG, exist_ok=True)

GATE_ORDER = ['none', 'omega', 'econ', 'debt', 'social', 'ledger', 'crash']
GATE_COLORS = {'none': '#2ca02c', 'omega': '#ff7f0e', 'econ': '#d62728',
                'debt': '#9467bd', 'social': '#8c564b', 'ledger': '#7f7f7f',
                'crash': '#000000'}

A = pd.read_csv(os.path.join(OUT, 'A_grid.csv'))
B = pd.read_csv(os.path.join(OUT, 'B_grid.csv'))
C = pd.read_csv(os.path.join(OUT, 'C_grid.csv'))


def gate_code(d):
    return d.binding_gate.map({g: i for i, g in enumerate(GATE_ORDER)}).to_numpy()


# ---------- Fig 1: 政策前沿 κ*(gA) / τ*(gA) / C 混合前沿（existing, mu=0.5）----------
def min_pass(d, pol, gA, mu=0.5, design='existing', phi=0.65):
    s = d[(d.transfer_design == design) & (d.mu_TM == mu) & (d.gA == gA)]
    if 'phi_max' in s.columns:
        s = s[s.phi_max == phi]
    ok = s[s.phase2_success]
    return float(ok[pol].min()) if len(ok) else math.nan


gAs_A = sorted(A.gA.unique())
gAs_B = sorted(B.gA.unique())
gAs_C = sorted(C.gA.unique())

k_star = [min_pass(A, 'kappa', g) for g in gAs_A]
t_star = [min_pass(B, 'tau_K', g) for g in gAs_B]
# C: 纯税（theta=0）最低 tau；纯股权（tau=0）最低 theta
t_theta0 = [min_pass(C[C.theta == 0.0], 'tau_K', g) for g in gAs_C]
th_tau0 = [min_pass(C[C.tau_K == 0.0], 'theta', g) for g in gAs_C]

fig, ax = plt.subplots(figsize=(8, 5.2))
ax.plot(gAs_A, k_star, 'o-', color='#1f77b4', label='A: κ* (exogenous claim, existing)')
ax.plot(gAs_B, t_star, 's-', color='#ff7f0e', label='B: τ^K* (tax only, existing)')
ax.plot(gAs_C, t_theta0, '^--', color='#2ca02c', label='C: min τ^K at θ=0 (equity 0)')
ax.plot(gAs_C, th_tau0, 'd--', color='#9467bd', label='C: min θ at τ^K=0 (tax 0)')
ax.set_xlabel('gA (automation capability growth)')
ax.set_ylabel('minimum passing policy level')
ax.set_title('P5 main_2: financing-policy frontier by gA (existing transfer, μ_TM=0.5)')
ax.set_ylim(-0.02, 1.05)
ax.grid(alpha=0.3)
ax.legend(fontsize=8, loc='upper right')
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'fig1_frontier.png'), dpi=150)
plt.close(fig)

# ---------- Fig 2: B 路 gA × τ^K 闸门热图（existing, mu=0.5）----------
b = B[(B.transfer_design == 'existing') & (B.mu_TM == 0.5) & (B.phi_max == 0.65)].copy()
tau_grid = sorted(b.tau_K.unique())
gA_grid = sorted(b.gA.unique())
mat = np.full((len(gA_grid), len(tau_grid)), np.nan)
succ = np.zeros_like(mat, dtype=bool)
for i, g in enumerate(gA_grid):
    for j, t in enumerate(tau_grid):
        r = b[(b.gA == g) & (b.tau_K == t)].iloc[0]
        mat[i, j] = GATE_ORDER.index(r.binding_gate)
        succ[i, j] = bool(r.phase2_success)

cmap = ListedColormap([GATE_COLORS[g] for g in GATE_ORDER])
fig, ax = plt.subplots(figsize=(9, 4.6))
im = ax.imshow(mat, aspect='auto', cmap=cmap, vmin=0, vmax=len(GATE_ORDER) - 1)
ax.set_xticks(range(len(tau_grid)))
ax.set_xticklabels([f'{x:.2f}' for x in tau_grid], fontsize=8)
ax.set_yticks(range(len(gA_grid)))
ax.set_yticklabels([f'{x:.3f}' for x in gA_grid])
ax.set_xlabel('τ^K')
ax.set_ylabel('gA')
ax.set_title('B route: gate map (existing, μ_TM=0.5). Green=success; orange=Ω<1; red=minC<Cmin')
for i in range(len(gA_grid)):
    for j in range(len(tau_grid)):
        ax.text(j, i, '✓' if succ[i, j] else '×', ha='center', va='center',
                color='white' if not succ[i, j] else 'black', fontsize=8)
handles = [plt.Line2D([0], [0], marker='s', ls='', color=GATE_COLORS[g], label=g)
           for g in GATE_ORDER]
ax.legend(handles=handles, fontsize=7, ncol=4, loc='upper center',
          bbox_to_anchor=(0.5, -0.18))
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'fig2_B_gate_heatmap.png'), dpi=150)
plt.close(fig)

# ---------- Fig 3: C 路 θ × τ^K 可行域（三 gA 面板, existing, mu=0.5）----------
c = C[(C.transfer_design == 'existing') & (C.mu_TM == 0.5)].copy()
theta_grid = sorted(c.theta.unique())
tau_grid_c = sorted(c.tau_K.unique())
panels = [0.30, 0.60, 1.00]
fig, axes = plt.subplots(1, 3, figsize=(13, 4.4), sharey=True)
for ax, g in zip(axes, panels):
    sub = c[c.gA == g]
    mat = np.full((len(theta_grid), len(tau_grid_c)), np.nan)
    succ = np.zeros_like(mat, dtype=bool)
    for i, th in enumerate(theta_grid):
        for j, t in enumerate(tau_grid_c):
            r = sub[(sub.theta == th) & (sub.tau_K == t)].iloc[0]
            mat[i, j] = GATE_ORDER.index(r.binding_gate)
            succ[i, j] = bool(r.phase2_success)
    ax.imshow(mat, aspect='auto', cmap=cmap, vmin=0, vmax=len(GATE_ORDER) - 1)
    ax.set_xticks(range(len(tau_grid_c)))
    ax.set_xticklabels([f'{x:.2f}' for x in tau_grid_c], fontsize=7, rotation=90)
    ax.set_title(f'gA={g:.2f}', fontsize=10)
    ax.set_xlabel('τ^K')
    for i in range(len(theta_grid)):
        for j in range(len(tau_grid_c)):
            ax.text(j, i, '✓' if succ[i, j] else '×', ha='center', va='center',
                    color='white' if not succ[i, j] else 'black', fontsize=7)
axes[0].set_ylabel('θ')
fig.suptitle('C route: feasible (τ^K, θ) region, existing transfer, μ_TM=0.5')
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'fig3_C_feasible_heatmap.png'), dpi=150)
plt.close(fig)

# ---------- Fig 4: Ω_min 随政策水平变化（A: κ; B: τ^K）按 gA 分组 ----------
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
for g in gAs_A:
    s = A[(A.transfer_design == 'existing') & (A.mu_TM == 0.5) & (A.phi_max == 0.65) & (A.gA == g)].sort_values('kappa')
    axes[0].plot(s.kappa, s.Omega_min, 'o-', ms=4, label=f'gA={g:.3f}')
axes[0].axhline(1.0, color='k', ls='--', lw=1)
axes[0].set_xlabel('κ (A road, exogenous claim)')
axes[0].set_ylabel('Ω_min')
axes[0].set_title('A: Ω_min vs κ')
axes[0].grid(alpha=0.3)
axes[0].legend(fontsize=7)
for g in gAs_B:
    s = B[(B.transfer_design == 'existing') & (B.mu_TM == 0.5) & (B.phi_max == 0.65) & (B.gA == g)].sort_values('tau_K')
    axes[1].plot(s.tau_K, s.Omega_min, 's-', ms=4, label=f'gA={g:.3f}')
axes[1].axhline(1.0, color='k', ls='--', lw=1)
axes[1].set_xlabel('τ^K (B road, capital tax)')
axes[1].set_ylabel('Ω_min')
axes[1].set_title('B: Ω_min vs τ^K')
axes[1].grid(alpha=0.3)
axes[1].legend(fontsize=7)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'fig4_omega_policy.png'), dpi=150)
plt.close(fig)

print('figures written to', FIG)
for f in sorted(os.listdir(FIG)):
    print(' ', f)

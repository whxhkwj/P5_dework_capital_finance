# -*- coding: utf-8 -*-
"""Figures for P5 con_capexit: ideal vs real frontier, tau/theta frontier, gate map, scan."""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

HERE = os.path.dirname(os.path.abspath(__file__))
AGENT = os.path.dirname(HERE)
OUT = os.path.join(AGENT, 'outputs')
FIG = os.path.join(AGENT, 'figs')
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({'font.size': 10, 'axes.grid': True, 'grid.alpha': 0.3})

grid = pd.read_csv(os.path.join(OUT, 'constraint_grid.csv'))
scan = pd.read_csv(os.path.join(OUT, 'single_factor_scan.csv'))

SCEN = ['S0_ideal', 'S1_mild', 'S2_strong', 'S3_severe']
COLORS = {'S0_ideal': '#1b9e77', 'S1_mild': '#7570b3', 'S2_strong': '#d95f02', 'S3_severe': '#e7298a'}
LABELS = {'S0_ideal': 'S0 ideal (no reaction)', 'S1_mild': 'S1 mild', 'S2_strong': 'S2 strong', 'S3_severe': 'S3 severe'}

GA = [0.145, 0.30, 0.60, 1.00, 1.50]

# ---------------------------------------------------------------------------
# Fig 1: ideal vs real frontier (A kappa*, B tau*, C min tau* over theta)
# ---------------------------------------------------------------------------
fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharey=False)

# A: kappa*
ax = axes[0]
a = grid[(grid.route == 'A') & (grid.scan_tag == 'grid')]
for scen in SCEN:
    s = a[a.scenario == scen].sort_values('gA')
    kstar = [s[(s.gA == g) & s.phase2_success].kappa.min() for g in GA]
    ax.plot(GA, kstar, marker='o', color=COLORS[scen], label=LABELS[scen])
ax.set_title('A: exogenous $\\kappa^*$ diagnostic')
ax.set_xlabel('gA'); ax.set_ylabel('min pass $\\kappa$')
ax.set_ylim(-0.05, 1.05); ax.legend(fontsize=7)

# B: tau* (mu=0.5)
ax = axes[1]
b = grid[(grid.route == 'B') & (grid.mu_TM == 0.50) & (grid.scan_tag == 'grid')]
for scen in SCEN:
    s = b[b.scenario == scen].sort_values('gA')
    tstar = []
    for g in GA:
        ss = s[s.gA == g]
        ok = ss[ss.phase2_success]
        tstar.append(ok.tau_K.min() if len(ok) else np.nan)
    ax.plot(GA, tstar, marker='s', color=COLORS[scen], label=LABELS[scen])
ax.set_title('B: capital-tax $\\tau^{K*}$ ($\\mu_{TM}=0.5$)')
ax.set_xlabel('gA'); ax.set_ylabel('min pass $\\tau^K$')
ax.set_ylim(-0.05, 1.05); ax.legend(fontsize=7)

# C: min tau* over theta
ax = axes[2]
c = grid[(grid.route == 'C') & (grid.scan_tag == 'grid')]
for scen in SCEN:
    s = c[c.scenario == scen].sort_values('gA')
    tstar = []
    for g in GA:
        ss = s[s.gA == g]
        ok = ss[ss.phase2_success]
        tstar.append(ok.tau_K.min() if len(ok) else np.nan)
    ax.plot(GA, tstar, marker='^', color=COLORS[scen], label=LABELS[scen])
ax.set_title('C: min pass $\\tau^K$ over $\\theta$')
ax.set_xlabel('gA'); ax.set_ylabel('min pass $\\tau^K$')
ax.set_ylim(-0.05, 1.05); ax.legend(fontsize=7)

fig.suptitle('Ideal upper bound vs real reaction: feasible financing frontier (P5 con_capexit)', y=1.02)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'ideal_vs_real_frontier.png'), dpi=150, bbox_inches='tight')
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 2: C route tau x theta frontier heatmaps (S0 vs S2)
# ---------------------------------------------------------------------------
TAU_B = [0.0, 0.25, 0.50, 0.75, 1.00]
TAU_C = [0.0, 0.15, 0.50, 0.75, 1.00]
TH_C = [0.0, 0.15, 0.50, 0.75, 1.00]
fig, axes = plt.subplots(1, 2, figsize=(12, 5))
for ax, scen, title in zip(axes, ['S0_ideal', 'S2_strong'],
                           ['S0 ideal: capture q=1', 'S2 strong: flight=1.0, erosion=.5']):
    s = c[(c.scenario == scen) & (c.gA == 0.60)]
    M = np.full((len(TAU_C), len(TH_C)), np.nan)
    O = np.full((len(TAU_C), len(TH_C)), np.nan)
    for i, t in enumerate(TAU_C):
        for j, th in enumerate(TH_C):
            ss = s[(s.tau_K == t) & (s.theta == th)]
            if len(ss):
                M[i, j] = 1.0 if ss.phase2_success.iloc[0] else 0.0
                O[i, j] = ss.Omega_min.iloc[0]
    cmap = ListedColormap(['#f4a582', '#92c5de'])
    ax.imshow(M, cmap=cmap, vmin=0, vmax=1, aspect='auto')
    for i in range(len(TAU_C)):
        for j in range(len(TH_C)):
            ax.text(j, i, f'{O[i,j]:.2f}', ha='center', va='center',
                    fontsize=8, color='black')
    ax.set_xticks(range(len(TH_C))); ax.set_xticklabels(TH_C)
    ax.set_yticks(range(len(TAU_C))); ax.set_yticklabels(TAU_C)
    ax.set_xlabel('public equity $\\theta$'); ax.set_ylabel('capital tax $\\tau^K$')
    ax.set_title(title)
fig.suptitle('C route $\\tau^K \\times \\theta$ frontier (gA=0.60; number = $\\Omega_{min}$)', y=1.02)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'tau_theta_frontier.png'), dpi=150, bbox_inches='tight')
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 3: failure gate map (B route, S2 strong, mu=0.5)
# ---------------------------------------------------------------------------
GATE_COLOR = {'none': '#1b9e77', 'omega': '#d95f02', 'econ': '#7570b3',
              'debt': '#999999', 'social': '#e7298a', 'ledger': '#000000'}
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
for ax, scen in zip(axes, ['S0_ideal', 'S2_strong']):
    s = b[b.scenario == scen]
    M = np.full((len(GA), len(TAU_B)), '', dtype=object)
    for i, g in enumerate(GA):
        for j, t in enumerate(TAU_B):
            ss = s[(s.gA == g) & (s.tau_K == t)]
            if len(ss):
                M[i, j] = ss.binding_gate.iloc[0]
    img = np.zeros((len(GA), len(TAU_B), 3))
    for i in range(len(GA)):
        for j in range(len(TAU_B)):
            img[i, j] = matplotlib.colors.to_rgb(GATE_COLOR.get(M[i, j], 'white'))
    ax.imshow(img, aspect='auto')
    for i in range(len(GA)):
        for j in range(len(TAU_B)):
            ax.text(j, i, M[i, j][:4], ha='center', va='center', fontsize=7, color='white')
    ax.set_xticks(range(len(TAU_B))); ax.set_xticklabels(TAU_B)
    ax.set_yticks(range(len(GA))); ax.set_yticklabels(GA)
    ax.set_xlabel('$\\tau^K$'); ax.set_ylabel('gA')
    ax.set_title(scen)
from matplotlib.patches import Patch
handles = [Patch(color=v, label=k) for k, v in GATE_COLOR.items()]
fig.legend(handles=handles, ncol=6, loc='lower center', fontsize=8)
fig.suptitle('B route failure-gate map ($\\mu_{TM}=0.5$): green=pass, orange=Omega<1, blue=consumption floor', y=1.02)
fig.tight_layout(rect=[0, 0.08, 1, 1])
fig.savefig(os.path.join(FIG, 'failure_gate_map.png'), dpi=150, bbox_inches='tight')
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 4: single-factor scan: capture mean & A_end/GDP vs factor
# ---------------------------------------------------------------------------
SCAN_FAC = [('scan_flight_tau', 'flight_tau', 'flight $\\tau$ elasticity'),
            ('scan_flight_theta', 'flight_theta', 'flight $\\theta$ elasticity'),
            ('scan_erosion', 'tax_capture_erosion', 'capture erosion'),
            ('scan_eta_theta', 'eta_theta', 'equity growth drag $\\eta_\\theta$')]
fig, axes = plt.subplots(2, 4, figsize=(16, 7), sharey='row')
for k, (tag, fac, title) in enumerate(SCAN_FAC):
    for row, metric in enumerate(['capture_mean', 'A_end_over_GDP']):
        ax = axes[row, k]
        for route, mk in [('B', 'o'), ('C', 's')]:
            x = scan[(scan.scan_tag == tag) & (scan.route == route)].sort_values(fac)
            ax.plot(x[fac], x[metric], marker=mk, label=f'route {route}',
                    color=COLORS['S1_mild'] if route == 'B' else COLORS['S2_strong'])
        ax.set_title(title, fontsize=9)
        ax.set_xlabel(fac); ax.set_ylabel(metric)
        ax.legend(fontsize=7)
fig.suptitle('Single-factor scans (other factors held at S0=0; anchor gA=0.60)', y=1.0)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'single_factor_scan.png'), dpi=150, bbox_inches='tight')
plt.close(fig)

print('figures written to', FIG)
for f in sorted(os.listdir(FIG)):
    print(' ', f)

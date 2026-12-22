# -*- coding: utf-8 -*-
"""Figures for P5 legitimacy/constraint agent."""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

AGENT_DIR = "/home/user/p2_work/P5_work_20261222/agents/con_legitimacy"
OUT_DIR = os.path.join(AGENT_DIR, "outputs")
FIG_DIR = os.path.join(AGENT_DIR, "figs")
os.makedirs(FIG_DIR, exist_ok=True)

df = pd.read_csv(os.path.join(OUT_DIR, "legit_grid.csv"))

GATES = ["omega", "econ", "debt", "social", "ledger", "none"]
GATE_COLORS = ["#d73027", "#fc8d59", "#7b3294", "#fdae61", "#4575b4", "#1a9850"]
CMAP = ListedColormap(GATE_COLORS)

# ---------------------------------------------------------------------------
# Fig 1: gate pass fractions by route
# ---------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(9, 4.8))
routes = ["A", "B", "C"]
gate_cols = [("L1", "L1_social_pass"), ("L2", "L2_coverage_pass"),
             ("L2b", "L2b_adequacy_pass"), ("L3", "L3_combined_pass"),
             ("L4-20", "L4_pass_20"), ("L4-50", "L4_pass_50")]
x = np.arange(len(routes))
w = 0.13
for i, (label, col) in enumerate(gate_cols):
    vals = [df[df.route == r][col].mean() for r in routes]
    ax.bar(x + i * w, vals, w, label=label)
ax.set_xticks(x + w * 2.5)
ax.set_xticklabels(["A (kappa)", "B (tax)", "C (tax+equity)"])
ax.set_ylabel("pass fraction")
ax.set_ylim(0, 1.05)
ax.legend(ncol=3, fontsize=8)
ax.set_title("L1/L2/L2b/L3/L4 pass fractions by route (all grids)")
ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "fig1_l1l2l3_compare.png"), dpi=150)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 2: coverage / adequacy vs stress
# ---------------------------------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
route_color = {"A": "#1f77b4", "B": "#d62728", "C": "#2ca02c"}
for rt, sub in df.groupby("route"):
    axes[0].scatter(sub.coverage_metric, sub.stress_peak, s=18, alpha=0.7,
                    c=route_color[rt], label=rt)
    axes[1].scatter(sub.adequacy, sub.stress_peak, s=18, alpha=0.7,
                    c=route_color[rt], label=rt)
axes[0].axvline(0.80, ls="--", c="k", lw=0.8)
axes[0].axhline(0.50, ls="--", c="k", lw=0.8)
axes[0].set_xlabel("headcount/population coverage (metric)")
axes[0].set_ylabel("peak stress")
axes[0].set_title("coverage vs pressure (headcount)")
axes[0].legend(fontsize=8)
axes[1].axvline(1.0, ls="--", c="k", lw=0.8)
axes[1].axhline(0.50, ls="--", c="k", lw=0.8)
axes[1].set_xlabel("adequacy = cash per recipient / Cmin")
axes[1].set_title("adequacy vs pressure")
axes[1].legend(fontsize=8)
for a in axes:
    a.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "fig2_coverage_vs_stress.png"), dpi=150)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 3: failure-gate maps
# ---------------------------------------------------------------------------
def gate_code(g):
    return GATES.index(g)

fig, axes = plt.subplots(1, 3, figsize=(13, 4.4))

# A: kappa x gA
A = df[(df.route == "A") & (df.transfer_design == "existing")]
piv = A.pivot_table(index="gA", columns="kappa", values="binding_gate",
                    aggfunc=lambda s: gate_code(s.mode()[0]))
axes[0].imshow(piv.values, cmap=CMAP, vmin=0, vmax=5, aspect="auto")
axes[0].set_title("A: kappa x gA (existing)")
axes[0].set_xticks(range(len(piv.columns))); axes[0].set_xticklabels(piv.columns)
axes[0].set_yticks(range(len(piv.index))); axes[0].set_yticklabels(piv.index)
axes[0].set_xlabel("kappa"); axes[0].set_ylabel("gA")

# B: tau x gA
B = df[(df.route == "B") & (df.transfer_design == "existing")]
piv = B.pivot_table(index="gA", columns="tau_K", values="binding_gate",
                    aggfunc=lambda s: gate_code(s.mode()[0]))
axes[1].imshow(piv.values, cmap=CMAP, vmin=0, vmax=5, aspect="auto")
axes[1].set_title("B: tau_K x gA (existing)")
axes[1].set_xticks(range(len(piv.columns))); axes[1].set_xticklabels(piv.columns)
axes[1].set_yticks(range(len(piv.index))); axes[1].set_yticklabels(piv.index)
axes[1].set_xlabel("tau_K")

# C: tau x theta
C = df[(df.route == "C") & (df.transfer_design == "existing")]
piv = C.pivot_table(index="theta", columns="tau_K", values="binding_gate",
                    aggfunc=lambda s: gate_code(s.mode()[0]))
axes[2].imshow(piv.values, cmap=CMAP, vmin=0, vmax=5, aspect="auto")
axes[2].set_title("C: theta x tau_K (existing)")
axes[2].set_xticks(range(len(piv.columns))); axes[2].set_xticklabels(piv.columns)
axes[2].set_yticks(range(len(piv.index))); axes[2].set_yticklabels(piv.index)
axes[2].set_xlabel("tau_K"); axes[2].set_ylabel("theta")

# legend
from matplotlib.patches import Patch
handles = [Patch(facecolor=c, label=g) for c, g in zip(GATE_COLORS, GATES)]
fig.legend(handles=handles, loc="lower center", ncol=6, fontsize=8)
fig.tight_layout(rect=(0, 0.12, 1, 1))
fig.savefig(os.path.join(FIG_DIR, "fig3_failure_gate_map.png"), dpi=150)
plt.close(fig)

print("figures written to", FIG_DIR)

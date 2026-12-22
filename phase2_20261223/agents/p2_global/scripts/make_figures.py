# -*- coding: utf-8 -*-
"""Generate p2_global figures from outputs/model_grid.csv and outputs/paths.csv."""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "outputs")
FIG = os.path.join(BASE, "figs")
os.makedirs(FIG, exist_ok=True)

df = pd.read_csv(os.path.join(OUT, "model_grid.csv"))
df = df[~df["is_reference"].astype(bool)]

REG = ["unilateral", "coordination", "fragmented", "capital_control"]
REG_LABEL = {
    "unilateral": "Unilateral (no coord.)",
    "coordination": "Coordination (min tax + register)",
    "fragmented": "Fragmented club",
    "capital_control": "Capital controls",
}
COLOR = {"unilateral": "#d62728", "coordination": "#2ca02c",
         "fragmented": "#ff7f0e", "capital_control": "#1f77b4"}

BASE_TIER = "base"
GA = 0.30

# ---------------------------------------------------------------------------
# Fig 1: feasibility heatmap — B route (tau grid) and C route (theta grid)
# ---------------------------------------------------------------------------
def heatmap(ax, sub, xcol, xvals, title):
    mat = np.full((len(REG), len(xvals)), np.nan)
    for i, r in enumerate(REG):
        for j, x in enumerate(xvals):
            q = sub[(sub.scenario == r) & (sub[xcol] == x)]
            if len(q):
                if bool(q.phase2_success.iloc[0]):
                    mat[i, j] = 2
                elif bool(q.viable.iloc[0]):
                    mat[i, j] = 1
                else:
                    mat[i, j] = 0
    cmap = matplotlib.colors.ListedColormap(["#f4a3a3", "#ffe08a", "#9edb9e"])
    ax.imshow(mat, cmap=cmap, vmin=0, vmax=2, aspect="auto")
    ax.set_xticks(range(len(xvals))); ax.set_xticklabels([f"{x:g}" for x in xvals])
    ax.set_yticks(range(len(REG))); ax.set_yticklabels([REG_LABEL[r] for r in REG], fontsize=8)
    ax.set_title(title, fontsize=10)
    for i in range(len(REG)):
        for j in range(len(xvals)):
            v = mat[i, j]
            txt = {2: "OK", 1: "viable", 0: "fail"}[v] if not np.isnan(v) else "-"
            ax.text(j, i, txt, ha="center", va="center", fontsize=7)

sub = df[(df.calibration == BASE_TIER) & (df.gA == GA)]
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
heatmap(axes[0], sub[sub.route == "B"], "tau_K", [0, .25, .5, .75, 1],
        "B route: tax rate $\\tau^K$ ($\\theta=0$)")
heatmap(axes[1], sub[sub.route == "C"], "theta", [0, .25, .5, .75, 1],
        "C route: public equity $\\theta$ ($\\tau^K=0$)")
fig.suptitle(f"p2_global feasibility map (base tier, gA={GA:g})  green=success, amber=viable, red=fail")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig1_feasibility_heatmap.png"), dpi=150)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 2: retained capital / stay share vs mobile share m, four regimes
# ---------------------------------------------------------------------------
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
corners = [("B", "tau_K", 1.0, "$\\tau^K=1,\\theta=0$"),
           ("C", "theta", 1.0, "$\\tau^K=0,\\theta=1$")]
for k, (route, col, val, lab) in enumerate(corners):
    for r in REG:
        q = sub[(sub.route == route) & (sub.scenario == r)]
        q = q[q[col] == val].sort_values("m")
        ax[k].plot(q.m, q.stay_share_end, marker="o", color=COLOR[r], label=REG_LABEL[r])
    ax[k].set_xlabel("mobile AI capital share $m$")
    ax[k].set_ylabel("stay share of mobile capital")
    ax[k].set_title(lab)
    ax[k].set_ylim(0, 1.02); ax[k].grid(alpha=.3)
ax[1].legend(fontsize=7, loc="lower right")
fig.suptitle("Capital retention vs mobile share (base tier, gA=.30)")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig2_stay_share_by_m.png"), dpi=150)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 3: Omega_min and A_end/GDP along tax / equity grid
# ---------------------------------------------------------------------------
fig, ax = plt.subplots(2, 2, figsize=(11, 7))
for r in REG:
    qb = sub[(sub.route == "B") & (sub.scenario == r)].sort_values("tau_K")
    qc = sub[(sub.route == "C") & (sub.scenario == r)].sort_values("theta")
    ax[0, 0].plot(qb.tau_K, qb.Omega_min, marker="o", color=COLOR[r], label=REG_LABEL[r])
    ax[0, 1].plot(qc.theta, qc.Omega_min, marker="o", color=COLOR[r], label=REG_LABEL[r])
    ax[1, 0].plot(qb.tau_K, qb.A_end_over_GDP, marker="o", color=COLOR[r], label=REG_LABEL[r])
    ax[1, 1].plot(qc.theta, qc.A_end_over_GDP, marker="o", color=COLOR[r], label=REG_LABEL[r])
ax[0, 0].axhline(1.0, ls="--", c="k", lw=.8); ax[0, 0].set_title("B: $\\Omega_{min}$ vs $\\tau^K$")
ax[0, 1].axhline(1.0, ls="--", c="k", lw=.8); ax[0, 1].set_title("C: $\\Omega_{min}$ vs $\\theta$")
ax[1, 0].set_title("B: public take A/GDP vs $\\tau^K$")
ax[1, 1].set_title("C: public take A/GDP vs $\\theta$")
for a in ax.flat:
    a.grid(alpha=.3); a.set_xlabel("policy level")
ax[0, 1].legend(fontsize=7)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig3_omega_ay_policy.png"), dpi=150)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 4: rent decomposition at theta=1 — immobile retained vs mobile escaped
# ---------------------------------------------------------------------------
eq = sub[(sub.route == "C") & (sub.theta == 1.0)].copy()
fig, ax = plt.subplots(figsize=(10, 4.5))
ms = sorted(eq.m.unique())
x = np.arange(len(REG))
width = 0.8 / len(ms)
for j, m in enumerate(ms):
    immobile, escaped = [], []
    for r in REG:
        q = eq[(eq.scenario == r) & (eq.m == m)]
        if len(q):
            immobile.append((1 - m) * 1.0)  # 不可移动份额滞留
            escaped.append(m * (1 - q.stay_share_end.iloc[0]))
        else:
            immobile.append(0); escaped.append(0)
    ax.bar(x + j * width - 0.4, immobile, width, label=f"immobile retained m={m:g}",
           color="#4c78a8")
    ax.bar(x + j * width - 0.4, escaped, width, bottom=immobile,
           label=f"mobile escaped m={m:g}", color="#e45756", alpha=.85)
ax.set_xticks(x); ax.set_xticklabels([REG_LABEL[r] for r in REG], fontsize=8)
ax.set_ylabel("share of total AI capital")
ax.set_title("Rent decomposition at $\\theta=1$ (base tier, gA=.30): retained immobile vs escaped mobile")
ax.legend(fontsize=7, ncol=2)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig4_rent_decomposition.png"), dpi=150)
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 5: success rate / min Omega over policy grid, regime x m
# ---------------------------------------------------------------------------
piv_s = df[~df.is_reference.astype(bool)].pivot_table(
    index="scenario", columns="m", values="phase2_success", aggfunc="mean")
piv_o = df[~df.is_reference.astype(bool)].pivot_table(
    index="scenario", columns="m", values="Omega_min", aggfunc="median")
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
im0 = ax[0].imshow(piv_s.values, cmap="RdYlGn", vmin=0, vmax=1, aspect="auto")
ax[0].set_xticks(range(len(piv_s.columns))); ax[0].set_xticklabels([f"{x:g}" for x in piv_s.columns])
ax[0].set_yticks(range(len(piv_s.index))); ax[0].set_yticklabels([REG_LABEL[r] for r in REG], fontsize=8)
ax[0].set_title("success rate over full policy grid")
for i in range(piv_s.shape[0]):
    for j in range(piv_s.shape[1]):
        ax[0].text(j, i, f"{piv_s.values[i,j]:.2f}", ha="center", va="center", fontsize=8)
im1 = ax[1].imshow(piv_o.values, cmap="viridis", aspect="auto")
ax[1].set_xticks(range(len(piv_o.columns))); ax[1].set_xticklabels([f"{x:g}" for x in piv_o.columns])
ax[1].set_yticks(range(len(piv_o.index))); ax[1].set_yticklabels([REG_LABEL[r] for r in REG], fontsize=8)
ax[1].set_title("median $\\Omega_{min}$ over grid")
for i in range(piv_o.shape[0]):
    for j in range(piv_o.shape[1]):
        ax[1].text(j, i, f"{piv_o.values[i,j]:.2f}", ha="center", va="center", fontsize=8, c="white")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig5_success_by_m.png"), dpi=150)
plt.close(fig)

print("figures written:", sorted(os.listdir(FIG)))

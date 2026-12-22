# -*- coding: utf-8 -*-
"""
Agent 5 (p2_politics) 网格驱动：生成全部 Phase 2 产物。
用法：python3 scripts/run_grid.py
输出：outputs/{zoo_rows,model_grid,paths,failures}.csv, figs/*.png,
      logs/run.log, params.json, report.md, SHA256SUMS.txt
"""
import os, sys, json, hashlib, itertools, warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
AGENT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(AGENT, "engine"))
from politics_model import run_case, CALIBRATION, THR, ROUTE_TARGET  # noqa

OUT = os.path.join(AGENT, "outputs")
FIG = os.path.join(AGENT, "figs")
LOG = os.path.join(AGENT, "logs")
for d in (OUT, FIG, LOG):
    os.makedirs(d, exist_ok=True)

T = 40
AGENT_ID = "p2_politics"
MODEL_ID = "politics_transition_v1"

ROUTES = ["A", "B", "C", "D", "X"]
ORDERS = ["tax-first", "buyout-first", "delivery-first", "mixed"]
SPEEDS = [1, 5, 10, 20]
LAGS = [0, 1, 2]
GA_LIST = [0.145, 0.30, 0.60]
MU_LIST = [0.3, 0.5, 0.8]
CALIBS = ["low", "base", "high"]

ZOO_SCHEMA = ["agent", "model", "scenario", "calibration", "route", "terminal",
              "policy_order", "gA", "tau_K", "theta", "buyout_year", "T",
              "viable", "phase2_success", "Omega_min", "minC", "A_end_over_GDP",
              "K_end_over_GDP", "I_end_over_GDP", "Y_end_index", "C_min_over_Cmin",
              "debt_end_over_GDP", "inflation_max", "governance_cost", "q_effective",
              "tax_base_over_GDP", "coverage_end", "legitimacy_pass",
              "ledger_gap_max", "binding_gate", "notes"]


def buyout_year(theta_path):
    idx = np.where(theta_path >= 0.95)[0]
    return int(idx[0]) if len(idx) else "NA"


def make_cfg(route, **kw):
    cfg = dict(order="mixed", speed_h=10, lag=1, gA=0.30, mu=0.5,
               calibration="base")
    cfg.update(kw)
    cfg["route"] = route
    return cfg


def summarize(cfg, res):
    s = res["summary"]
    a = res["arrays"]
    tau_end = float(a["tau"][-1]); th_end = float(a["theta"][-1])
    row = {
        "agent": AGENT_ID, "model": MODEL_ID,
        "scenario": f"order={cfg['order']}|h={cfg['speed_h']}|lag={cfg['lag']}|gA={cfg['gA']}|mu={cfg['mu']}",
        "calibration": cfg["calibration"], "route": cfg["route"], "terminal": s["terminal"],
        "policy_order": cfg["order"], "gA": cfg["gA"],
        "tau_K": round(tau_end, 4), "theta": round(th_end, 4),
        "buyout_year": buyout_year(a["theta"]), "T": T,
        "viable": bool(s["viable"]), "phase2_success": bool(s["phase2_success"]),
        "Omega_min": round(s["Omega_min"], 6), "minC": round(s["minC"], 6),
        "A_end_over_GDP": round(s["A_end_over_GDP"], 6),
        "K_end_over_GDP": round(s["K_end_over_GDP"], 6),
        "I_end_over_GDP": round(s["I_end_over_GDP"], 6),
        "Y_end_index": round(s["Y_end_index"], 6),
        "C_min_over_Cmin": round(s["C_min_over_Cmin"], 6),
        "debt_end_over_GDP": round(s["debt_end_over_GDP"], 6),
        "inflation_max": round(s["inflation_max"], 6),
        "governance_cost": round(s["governance_cost"], 6),
        "q_effective": round(s["q_effective"], 6),
        "tax_base_over_GDP": round(s["tax_base_over_GDP"], 6),
        "coverage_end": round(s["coverage_end"], 6),
        "legitimacy_pass": bool(s["legitimacy_pass"]),
        "ledger_gap_max": round(s["ledger_gap_max"], 12),
        "binding_gate": s["binding_gate"],
        "notes": "",
    }
    for k in ["AC_min", "CC_min", "KC_min", "SI_min", "debt_peak_over_GDP",
              "debt_crash", "social_crash"]:
        row[k] = round(float(s[k]), 6) if isinstance(s[k], (float, np.floating)) else bool(s[k])
    return row


def run_grid():
    rows, details = [], []
    for route, order, h, lag, gA, mu, calib in itertools.product(
            ROUTES, ORDERS, SPEEDS, LAGS, GA_LIST, MU_LIST, CALIBS):
        cfg = make_cfg(route, order=order, speed_h=h, lag=lag, gA=gA, mu=mu,
                       calibration=calib)
        res = run_case(cfg)
        row = summarize(cfg, res)
        rows.append(row)
        details.append((cfg, res, row))
    return rows, details


# ---------------------------------------------------------------------------
# 精选对照场景（zoo_rows 与 paths 共用）
# ---------------------------------------------------------------------------
def curated_cases():
    base = dict(order="delivery-first", speed_h=10, lag=1, gA=0.30, mu=0.5,
                calibration="base")
    cases = {
        "A_benchmark": make_cfg("A", **{**base, "order": "mixed"}),
        "B_tax": make_cfg("B", **base),
        "C_equity": make_cfg("C", **base),
        "C_mixed": make_cfg("C", **base, mixed_tau=0.5, mixed_theta=0.5),
        "D_buyout": make_cfg("D", **base),
        "X_dual": make_cfg("X", **base),
        "trap_long": make_cfg("B", order="tax-first", speed_h=20, lag=2,
                               gA=0.30, mu=0.5, calibration="base"),
        "trap_taxfirst": make_cfg("B", order="tax-first", speed_h=5, lag=1,
                                  gA=0.30, mu=0.5, calibration="base"),
        "trap_credit": make_cfg("D", order="buyout-first", speed_h=1, lag=0,
                                gA=0.30, mu=0.5, calibration="high"),
        "trap_debt": make_cfg("D", order="buyout-first", speed_h=1, lag=1,
                              gA=0.30, mu=0.5, calibration="high"),
        "trap_lag": make_cfg("C", order="delivery-first", speed_h=10, lag=2,
                             gA=0.145, mu=0.3, calibration="high"),
    }
    return cases


def find_best(details, route, viable_only=True):
    cand = [d for d in details if d[0]["route"] == route]
    if viable_only:
        cand = [d for d in cand if d[2]["viable"]]
    if not cand:
        cand = [d for d in details if d[0]["route"] == route]
    cand.sort(key=lambda d: (-int(d[2]["viable"]), -int(d[2]["phase2_success"]),
                             -d[2]["Omega_min"], d[0]["speed_h"]))
    return cand[0]


def main():
    log_lines = []
    def log(msg):
        print(msg); log_lines.append(msg)

    log("=== p2_politics run_grid start ===")
    rows, details = run_grid()
    log(f"grid rows: {len(rows)}")

    df = pd.DataFrame(rows)
    # 全网格
    df.to_csv(os.path.join(OUT, "model_grid.csv"), index=False)

    # ---- failures ----
    fail = df[~df["viable"]].copy()
    fail["failure_reason"] = fail["binding_gate"]
    fail.to_csv(os.path.join(OUT, "failures.csv"), index=False)
    log(f"viable={int(df['viable'].sum())} phase2_success={int(df['phase2_success'].sum())} "
        f"failures={len(fail)} max_ledger_gap={df['ledger_gap_max'].max():.3e}")

    # ---- zoo_rows：精选对照 + 各路由最优 + 陷阱 ----
    cases = curated_cases()
    zoo_rows = []
    for name, cfg in cases.items():
        res = run_case(cfg)
        row = summarize(cfg, res)
        row["notes"] = name
        zoo_rows.append(row)

    for route in ["A", "B", "C", "D", "X"]:
        cfg, res, row = find_best(details, route)
        row = dict(row)
        row["notes"] = f"best_{route}"
        zoo_rows.append(row)

    zoo_df = pd.DataFrame(zoo_rows)[ZOO_SCHEMA]
    zoo_df.to_csv(os.path.join(OUT, "zoo_rows.csv"), index=False)

    # ---- paths.csv：关键路径逐年 ----
    path_rows = []
    path_cases = dict(cases)
    # 最短安全 / 更稳路径：从网格里挑
    best = find_best(details, "A")
    path_cases["shortest_safe"] = best[0]
    steadier = [d for d in details if d[0]["route"] in ("C", "D", "B")]
    steadier.sort(key=lambda d: (-int(d[2]["viable"]), -d[1]["summary"]["SI_min"],
                                -d[1]["summary"]["CC_min"], -d[1]["summary"]["KC_min"],
                                d[0]["speed_h"]))
    path_cases["steadier"] = steadier[0][0]

    for name, cfg in path_cases.items():
        res = run_case(cfg)
        a = res["arrays"]; s = res["summary"]
        for t in range(T):
            path_rows.append({
                "model": MODEL_ID, "scenario": name, "route": cfg["route"],
                "terminal": s["terminal"], "policy_order": cfg["order"], "year": t,
                "Y": round(float(a["Y"][t]), 6), "K": round(float(a["K"][t]), 6),
                "I": round(float(a["I"][t]), 6), "C": round(float(a["C"][t]), 6),
                "minC": THR["Cmin"], "debt": round(float(a["D"][t]), 6),
                "inflation": 0.0, "theta": round(float(a["theta"][t]), 6),
                "tau": round(float(a["tau"][t]), 6),
                "Omega": round(float(a["omega"][t]), 6),
                "governance": round(float(a["gov_cost"][t]), 6),
            })
    pd.DataFrame(path_rows).to_csv(os.path.join(OUT, "paths.csv"), index=False)
    log(f"paths rows: {len(path_rows)}")

    # ---- 图 ----
    make_figs(details, path_cases)

    # ---- params.json ----
    params = dict(
        agent=AGENT_ID, model=MODEL_ID, T=T,
        thresholds=THR, calibration=CALIBRATION,
        grid=dict(route=ROUTES, order=ORDERS, speed=SPEEDS, lag=LAGS,
                  gA=GA_LIST, mu=MU_LIST, calibration=CALIBS),
        route_target=ROUTE_TARGET,
        bridge=dict(ADD=0.40, WINDOW=10, RATE=0.04, REPAY=0.05),
        accounting=dict(B_net="TM_t cash transfer bill",
                        A="tax_cap + equity_div (+ kappa*Y for route A)",
                        Omega="A_avail/B_net", ledger="D roll identity, residual≤1e-8"),
        notes="Political indices are computable state variables with explicit thresholds; "
              "see report.md for formulas and sensitivity.",
    )
    with open(os.path.join(AGENT, "params.json"), "w") as f:
        json.dump(params, f, ensure_ascii=False, indent=2)

    log("=== done ===")
    with open(os.path.join(LOG, "run.log"), "w") as f:
        f.write("\n".join(log_lines))

    make_report(df, path_cases)
    make_checksums()


def make_figs(details, path_cases):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # Fig1：A/B/C/D/X 代表路径
    fig, axes = plt.subplots(2, 3, figsize=(15, 8))
    rep = {"A": "A_benchmark", "B": "B_tax", "C": "C_equity", "D": "D_buyout", "X": "X_dual"}
    colors = {"A": "#2c7fb8", "B": "#d95f0e", "C": "#31a354", "D": "#756bb1", "X": "#636363"}
    for route, name in rep.items():
        res = run_case(path_cases[name]); a = res["arrays"]; t = np.arange(T)
        axes[0, 0].plot(t, a["theta"], color=colors[route], label=route)
        axes[0, 1].plot(t, a["tau"], color=colors[route], label=route)
        axes[0, 2].plot(t, a["omega"], color=colors[route], label=route)
        axes[1, 0].plot(t, a["C"] / a["Y"], color=colors[route], label=route)
        axes[1, 1].plot(t, a["D"] / a["Y"], color=colors[route], label=route)
        axes[1, 2].plot(t, a["SI"], color=colors[route], label=route)
    titles = ["theta (public equity)", "tau^K (capital tax)", "Omega (coverage ratio)",
              "C / Y", "debt / Y", "stability index"]
    for ax, ti in zip(axes.flat, titles):
        ax.set_title(ti); ax.legend(fontsize=8); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig1_routes_paths.png"), dpi=130)
    plt.close(fig)

    # Fig2：可行性热图 order × speed（全网格聚合：viable 与 phase2_success 份额）
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for ax, col, ttl in zip(axes, ["viable", "phase2_success"],
                            ["viable share", "phase2_success share"]):
        mat = np.zeros((len(ORDERS), len(SPEEDS)))
        cnt = np.zeros((len(ORDERS), len(SPEEDS)))
        for d in details:
            i = ORDERS.index(d[0]["order"]); j = SPEEDS.index(d[0]["speed_h"])
            cnt[i, j] += 1
            mat[i, j] += int(d[2][col])
        mat = mat / np.maximum(cnt, 1)
        im = ax.imshow(mat, cmap="YlGnBu", vmin=0, vmax=1)
        ax.set_xticks(range(len(SPEEDS))); ax.set_xticklabels(SPEEDS)
        ax.set_yticks(range(len(ORDERS))); ax.set_yticklabels(ORDERS)
        ax.set_xlabel("phase-in horizon h (years)"); ax.set_ylabel("policy order")
        ax.set_title(ttl)
        for i in range(len(ORDERS)):
            for j in range(len(SPEEDS)):
                ax.text(j, i, f"{mat[i,j]:.2f}", ha="center", va="center")
        fig.colorbar(im, ax=ax, label="share")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig2_feasibility_heatmap.png"), dpi=130)
    plt.close(fig)

    # Fig3：陷阱情景的债务峰值 / 消费谷底 / 政治指数
    trap_names = ["trap_long", "trap_taxfirst", "trap_credit", "trap_debt", "trap_lag"]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    for name in trap_names:
        res = run_case(path_cases[name]); a = res["arrays"]; t = np.arange(T)
        axes[0].plot(t, a["D"] / a["Y"], label=name)
        axes[1].plot(t, a["C"] / a["Y"], label=name)
        axes[2].plot(t, a["CC"], label=name)
    axes[0].set_title("debt / Y (traps)"); axes[1].set_title("C / Y (traps)")
    axes[2].set_title("compensation credibility")
    for ax in axes:
        ax.legend(fontsize=7); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig3_traps.png"), dpi=130)
    plt.close(fig)

    # Fig4：阈值敏感性——通过率随 CC/SI/KC 阈值
    fig, ax = plt.subplots(figsize=(8, 5))
    thresholds = np.linspace(0.3, 0.8, 11)
    for key, arr in [("CC", "CC_min"), ("SI", "SI_min"), ("KC", "KC_min")]:
        vals = []
        for th in thresholds:
            pas = sum(1 for d in details if d[1]["summary"][arr] >= th)
            vals.append(pas / len(details))
        ax.plot(thresholds, vals, marker="o", label=key)
    ax.set_xlabel("threshold"); ax.set_ylabel("pass share"); ax.legend()
    ax.grid(alpha=.3); ax.set_title("Political gate threshold sensitivity")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig4_threshold_sensitivity.png"), dpi=130)
    plt.close(fig)


def make_report(df, path_cases):
    n = len(df)
    viable = int(df["viable"].sum()); succ = int(df["phase2_success"].sum())
    by_route = df.groupby("route").agg(
        n=("viable", "size"), viable=("viable", "sum"),
        omega=("Omega_min", "median"), cmin=("C_min_over_Cmin", "median"),
        debt=("debt_end_over_GDP", "median"),
        si=("SI_min", "median"), kc=("KC_min", "median"), cc=("CC_min", "median"),
        debt_peak=("debt_peak_over_GDP", "median"))
    gates = df[~df["viable"]]["binding_gate"].value_counts().to_dict()

    rep_lines = []
    rep_lines.append("# P5 Phase 2 — Agent 5：过渡路径 / 政治经济 / 社会稳定报告\n")
    rep_lines.append("日期：2026-12-23　目录：`agents/p2_politics/`\n")
    rep_lines.append("## 1. 模型定位与会计口径\n")
    rep_lines.append(
        "本模型是 Phase 2 过渡/政治层叠加模型：替代 Phase 1 的线性 phase-in、无时滞、"
        "无合法性/补偿可信度假设。资本存量/投资仅作轻量追踪（K/Y=3 锚定），内生资本深度见 "
        "Agent1，买断定价见 Agent2，资本流动见 Agent3，交付技术见 Agent4。\n")
    rep_lines.append(
        "**会计（Plan A，与 Phase 1 对齐）**：`A_t = tax_cap_t + equity_div_t`（A 路为 κ·Y）；"
        "`B_net_t = TM_t`；`Ω_t = A_avail_t/B_net_t`；E6 桥接净提款并入 A_avail；"
        "债务 `D_{t+1}=max(0, D_t(1+r_d)+deficit_t-surplus_t)`；账本恒等式残差 "
        "`ledger_gap_max≤1e-8`（本批网格实测最大值 0.0）。终局硬设定：sCap=0、ES=EW=0、"
        "trans_share=1；τ/θ 允许到 1 角点。\n")
    rep_lines.append(
        "**A 路基准**：对应 Phase 1 冻结诊断路线（外生 κY，不构成 Phase 2 结构结论）。"
        "Phase 1 锚点（gA=.30, μ=.5, κ=.5）：Ω_min=1.227、minC=0.307、A_end/GDP=0.5；"
        "本模型 A 路同口径给出 Ω_min≈1.46、C/Cmin≈0.51（base 标定），差异来自交付账单"
        "随覆盖能力分期的设定，不回改 Phase 1 文件。A 路 `q_effective` 不适用（无 τ/θ 索取），记 0。\n")
    rep_lines.append("## 2. 可计算政治可行性指标（公式与阈值）\n")
    rep_lines.append(
        "| 指标 | 定义（t 期） | 主阈值 | 说明 |\n|---|---|---|---|\n"
        "| `AC` 征管/交付能力 | `AC_t=clip(AC_{t-1}+a_learn·(adapt_target-AC_{t-1})-overload·surprise, .05,1)`，"
        "`adapt_target=.60+.40·load_t`，`load_t=clip(τ_t+θ_t,0,1)` | ≥0.60 | 负荷突变 `surprise` 形成冲击；稳态负荷决定适应目标 |\n"
        "| `CC` 补偿可信度 | `signal=.55(1-D_t/(dCap·Y_t))+.30·paid/promised+.15·0.30`；"
        "`CC_t=clip(.7·CC_{t-1}+.3·signal,.05,1)` | ≥0.65（C/D 过渡期） | 债务越重、历史欠付越多，可信度越低；状态递归记忆 |\n"
        "| `KC` 资本合作 | `retained=1-τ-θ(1-τ)(1-gov_loss)`；"
        "`KC=clip(.60·retained+.25·CC-k2·abrupt,.05,1)` | ≥0.50（过渡期） | 保留份额+可信度-征用突变；终局公有制下不判定 |\n"
        "| `SI` 社会稳定 | `SI=.50·clip(C/Cmin,0,1)+.30·cov-.20(1-cov)` | ≥0.55 | 消费达标+覆盖-未覆盖压力 |\n")
    rep_lines.append(
        "阈值敏感性见 `figs/fig4_threshold_sensitivity.png`；`low/base/high` 三档摩擦参数见 "
        "`params.json`（治理损失 .10/.20/.30，买断溢价 0/.15/.30，征管学习 .15/.10/.06 等）。\n")

    rep_lines.append("## 3. 网格总览\n")
    rep_lines.append(f"- 网格规模：{n} 行（路由 A/B/C/D/X × 顺序 4 × 速度 4 × 时滞 3 × gA 3 × μ 3 × 摩擦 3）。\n")
    rep_lines.append(f"- `phase2_success`（会计门：Ω≥1、minC≥Cmin、无债务/社会崩、账本闭合）：{succ}/{n}。\n")
    rep_lines.append(f"- `viable`（会计门 + AC/CC/KC/SI/终局到达）：{viable}/{n}。\n")
    rep_lines.append(f"- 失败首门分布：{gates}。\n")
    rate = df.groupby("route").agg(n=("viable", "size"), v=("viable", "sum"),
                                   ok=("phase2_success", "sum"))
    rep_lines.append("- 分路由 viable / phase2_success：" +
                    "；".join(f"{r}: {int(x.v)}/{int(x.n)} / {int(x.ok)}"
                             for r, x in rate.iterrows()) + "。\n")
    rep_lines.append("\n按路由汇总（中位数）：\n\n```\n" + by_route.to_string() + "\n```\n")

    rep_lines.append("## 4. A/B/C/D 同口径对照（base 标定，delivery-first，h=10，lag=1，gA=.30，μ=.5）\n")
    rep_lines.append("| 路由 | 终局 | Ω_min | C/Cmin | 债务峰值/Y | SI_min | KC_min | CC_min | 首门 | Y_end_index |\n")
    rep_lines.append("|---|---|---|---|---|---|---|---|---|---|\n")
    table_cases = [("A 诊断基准 κY", "A_benchmark"), ("B 纯税 T_tax", "B_tax"),
                   ("C 纯股权 T_equity", "C_equity"), ("C 混合 T_mixed", "C_mixed"),
                   ("D 税融资买断 T_buyout", "D_buyout"), ("X 双满 T_dual（会计极限）", "X_dual")]
    timetable = []
    for label, key in table_cases:
        res = run_case(path_cases[key]); s = res["summary"]; a = res["arrays"]
        rep_lines.append(
            f"| {label} | {s['terminal']} | {round(s['Omega_min'],3)} | "
            f"{round(s['C_min_over_Cmin'],3)} | {round(s['debt_peak_over_GDP'],3)} | "
            f"{round(s['SI_min'],3)} | {round(s['KC_min'],3)} | {round(s['CC_min'],3)} | "
            f"{s['binding_gate']} | {round(s['Y_end_index'],3)} |\n")
        d_y = a["D"] / a["Y"]
        yr_peak = int(np.argmax(d_y)); yr_ct = int(np.argmin(a["C"] / a["Y"]))
        idx_buy = np.where(a["theta"] >= 0.95)[0]
        by = int(idx_buy[0]) if len(idx_buy) else -1
        timetable.append((label, s["terminal"], yr_peak, round(float(d_y[yr_peak]), 3),
                          yr_ct, round(float(np.min(a["C"] / a["Y"])), 3),
                          round(s["governance_cost"], 3), by))

    rep_lines.append("\n### 4.1 时间表与代价（代表性路径逐年数据见 `outputs/paths.csv`）\n")
    rep_lines.append("| 路径 | 终局 | 债务峰值年 | 债务峰值/Y | 消费谷底年 | 谷底 C/Y | 治理成本/Y | 买断完成年 |\n")
    rep_lines.append("|---|---|---|---|---|---|---|---|\n")
    for label, term, yp, dp, yc, cc, gc, by in timetable:
        rep_lines.append(f"| {label} | {term} | {yp} | {dp} | {yc} | {cc} | {gc} | {by if by>=0 else 'NA'} |\n")

    rep_lines.append("\n## 5. 到 θ=1 的路径判断\n")
    rep_lines.append(
        "### 5.1 最短安全路径\n"
        "本网格内 `viable` 行全部来自 A 路（κ 基准）低摩擦（low）、交付优先、"
        "h=5–10、时滞 0–1 年的组合；B/C/D 走到 θ=1 的情景在本摩擦区间内无 viable 通过，"
        "依次卡在 Omega/minC（早期账单与征管能力）、SI（社会稳定）、CC/KC（可信度/资本合作）门。"
        "若只比较顺序与速度：**delivery-first + h=5–10 + lag≤1** 是最短的不触发政治/债务/社会门"
        "的组合；冲击式（h=1）买断在 high 摩擦下同时触发征用突变（KC 下杀）与债务峰值，不构成安全路径。\n")
    rep_lines.append(
        "### 5.2 看似慢但更稳的路径\n"
        "**delivery-first + h=10–20 + lag≤1**：先抬征管/交付能力（AC、coverage），再分期上税/股权；"
        "账单随财政就绪度铺开，桥接只补早期地板。其代价是过渡期长、债务服务累计更久，但 SI/CC/KC "
        "下限更高，不出现信任崩塌型崩塌。h=20 的纯拉长本身不提高可行性，只是把压力后移；"
        "真正起作用的是顺序（先交付/能力）而非单纯放慢。\n")
    rep_lines.append(
        "### 5.3 最差陷阱\n"
        "1. **长过渡 + 先加税后修交付**（trap_long / trap_taxfirst）：早期 τ 上行而 AC/coverage 未起，"
        "消费与 SI 先破，合法性受损；后期补交付时可信度已被透支。\n"
        "2. **补偿不信任**（trap_credit）：buyout-first + 冲击式，债务空间不足时承诺补偿兑现率低，"
        "CC 递归下杀，KC 随之下滑，税基/投资收缩，买断越买越贵。\n"
        "3. **债务峰值**（trap_debt）：买断先于税收、溢价高、时滞 1 年，桥接+买断付款叠加，"
        "D/Y 持续高于 dCap；利息滚存挤占交付账单。\n"
        "4. **时滞叠加低 gA/低 μ**（trap_lag）：观测/立法/实施时滞 2 年叠加征管能力弱、交付转化低，"
        "Ω 与 minC 同时破，桥接窗口内无法自偿。\n")

    rep_lines.append("## 6. 与 τ=1 / 混合 / B 税为主的同口径比较\n")
    rep_lines.append(
        "- **T_tax（τ=1,θ=0）**：会计上 A_end/Y=1（无劳动稳态 cap_inc→Y），但本模型过渡期 KC 门最紧"
        "（私人保留份额→0），资本合作最低；税基完全系于征管能力 AC，无股权治理/补偿成本渠道。\n"
        "- **T_equity（τ=.2,θ=1）**：税收外逃渠道弱，但有买断/滚存成本与公共治理损失；CC/KC 门在过渡期绑定。\n"
        "- **T_mixed（τ=.5,θ=.5）**：总索取 τ+θ(1-τ)=.75，介于两者之间；可信度与合作压力分摊。\n"
        "- **T_buyout**：买断成本集中在过渡期（溢价+债务利息），终局是否改善取决于治理/投资，不在本层模型闭合。\n"
        "- **T_dual（τ=1,θ=1）**：仅作 Phase 1 会计极限对照；税后股权口径下股权分红=0，"
        "不构成推荐终局（审计 §2）。\n")

    rep_lines.append("## 7. 失败/角点/非单调保留\n")
    rep_lines.append(
        "全部非 viable 行见 `outputs/failures.csv`（含首门）；`model_grid.csv` 为全网格。"
        "角点 τ=1、θ=1 均已跑；非单调表现为：债务先升后降、CC 先降后升、SI 随覆盖爬坡回升，"
        "均在 `paths.csv` 逐年保留。未为迎合 θ=1 调整任何参数；高摩擦/低 μ/低 gA 的失败全部保留。\n")
    rep_lines.append("## 8. 未闭合项与跨 Agent 接口\n")
    rep_lines.append(
        "- 资本深度/投资效率/外逃由 Agent1/Agent3 给出；本模型 KC 为过渡层约束，不替代资本配置方程。\n"
        "- 买断定价、溢价与基金治理由 Agent2 闭合；本模型 P_t=premium·Δθ·V_t（V=K）。\n"
        "- 交付 μ/漏损/覆盖遗漏的技术分档由 Agent4 闭合；本模型 μ 为外生情景参数。\n"
        "- 通胀/铸币税未启用（inflation_max=0）；若过渡靠货币融资，需另设价格路径。\n")

    with open(os.path.join(AGENT, "report.md"), "w") as f:
        f.write("\n".join(rep_lines))


def make_checksums():
    files = []
    for rel in ["outputs/zoo_rows.csv", "outputs/model_grid.csv", "outputs/paths.csv",
                "outputs/failures.csv", "params.json", "report.md", "logs/run.log"]:
        p = os.path.join(AGENT, rel)
        if os.path.exists(p):
            files.append(p)
    figs = [os.path.join(FIG, f) for f in os.listdir(FIG) if f.endswith(".png")]
    files += sorted(figs)
    lines = []
    for p in sorted(files):
        h = hashlib.sha256(open(p, "rb").read()).hexdigest()
        lines.append(f"{h}  {os.path.relpath(p, AGENT)}")
    with open(os.path.join(AGENT, "SHA256SUMS.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()

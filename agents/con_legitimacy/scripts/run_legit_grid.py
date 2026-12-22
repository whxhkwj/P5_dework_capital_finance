# -*- coding: utf-8 -*-
"""
P5 constraint agent: legitimacy / social-stability / ration-legitimacy gates.

L1 = P4 原社会门 (stress / social_crash; uncovered unemployment pressure,
     consecutive periods above threshold).
L2 = 覆盖率门 (population/recipient coverage >= threshold AND Omega_min >= 1).
L3 = 综合门 (minC >= Cmin AND Omega_min >= 1 AND coverage >= threshold
     AND no social/debt crash).
L4 = 消费/配给断裂指数 (joint rupture index; sensitivity reported).

Runs A (exogenous kappa), B (capital income tax), C (tax + public equity) on
all grids; keeps every failure / non-monotone cell, including theta=1 / tau=1.
No P4/P3/shared-root/other-agent files are touched.
"""
import os
import sys
import json
import time
import hashlib
import itertools
import traceback
from datetime import datetime

import numpy as np
import pandas as pd

AGENT_DIR = "/home/user/p2_work/P5_work_20261222/agents/con_legitimacy"
ENGINE_DIR = os.path.join(AGENT_DIR, "engine")
sys.path.insert(0, ENGINE_DIR)

import china_macro_model_p5 as M  # noqa: E402

OUT_DIR = os.path.join(AGENT_DIR, "outputs")
FIG_DIR = os.path.join(AGENT_DIR, "figs")
LOG_DIR = os.path.join(AGENT_DIR, "logs")
for d in (OUT_DIR, FIG_DIR, LOG_DIR):
    os.makedirs(d, exist_ok=True)

LOG_PATH = os.path.join(LOG_DIR, "run.log")
LOG_FH = open(LOG_PATH, "a", encoding="utf-8")


def log(msg):
    line = "[%s] %s" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), msg)
    print(line, flush=True)
    LOG_FH.write(line + "\n")
    LOG_FH.flush()


# ----------------------------------------------------------------------------
# Gate definitions (explicit; also repeated in report.md)
# ----------------------------------------------------------------------------
CCOV_MAIN = 0.80          # L2 main coverage threshold
CCOV_ALT = 0.90           # L2 conservative alternative
STRESS_THRESH = 0.50      # par.stress_thresh
TAU = 1.0 - 1e-12
OMEGA_TOL = 1.0 - 1e-12

# Defaults held fixed (P5 base: chi_endog=False, sCap=0, trans_share=1,
# ration_finance=True, T=80; unspecified params stay at engine defaults).
FIXED = dict(
    chi_endog=False, sCap=0.0, trans_share=1.0, ration_finance=True,
    phi_base=0.15, resp=0.50, eta=0.40, eta_theta=0.0, gov_loss=0.0,
    flight_tau=0.0, flight_theta=0.0, tax_capture_erosion=0.0,
    theta_max=1.0, dCap=0.73, B_gov0=0.685, land0=0.036,
    transfer_leakage=0.0, coverage_omit=0.0, transition_years=0,
)


def build_runs():
    gA_core = [0.145, 0.30, 0.60, 1.00, 1.50]
    mu_core = [0.30, 0.50, 0.80]
    runs = []

    # A: exogenous kappa diagnostic
    for gA, kappa, mu, phi_max in itertools.product(
            gA_core, [0.0, 0.25, 0.50, 0.75, 1.0], mu_core, [0.50, 0.65, 0.80]):
        runs.append(dict(route="A", mode="kappa", gA=gA, kappa=kappa,
                         tau_K=0.15, theta=0.0, mu=mu, design="existing",
                         phi_max=phi_max, univ_rate=np.nan))
    for gA, kappa, mu, ur in itertools.product(
            gA_core, [0.0, 0.25, 0.50, 0.75, 1.0], mu_core, [0.20, 0.30, 0.40]):
        runs.append(dict(route="A", mode="kappa", gA=gA, kappa=kappa,
                         tau_K=0.15, theta=0.0, mu=mu, design="universal",
                         phi_max=0.65, univ_rate=ur))

    # B: capital income tax
    for gA, tau, mu in itertools.product(
            gA_core, [0.0, 0.25, 0.50, 0.75, 1.0], mu_core):
        runs.append(dict(route="B", mode="tax", gA=gA, kappa=0.0,
                         tau_K=tau, theta=0.0, mu=mu, design="existing",
                         phi_max=0.65, univ_rate=np.nan))
    for gA, tau, mu in itertools.product(
            gA_core, [0.0, 0.25, 0.50, 0.75, 1.0], mu_core):
        runs.append(dict(route="B", mode="tax", gA=gA, kappa=0.0,
                         tau_K=tau, theta=0.0, mu=mu, design="universal",
                         phi_max=0.65, univ_rate=0.30))

    # C: tax + public equity
    for gA, tau, theta in itertools.product(
            gA_core, [0.0, 0.15, 0.50, 0.75, 1.0], [0.0, 0.15, 0.50, 0.75, 1.0]):
        runs.append(dict(route="C", mode="equity", gA=gA, kappa=0.0,
                         tau_K=tau, theta=theta, mu=0.50, design="existing",
                         phi_max=0.65, univ_rate=np.nan))
    for gA, tau, theta, mu in itertools.product(
            [0.30, 0.60, 1.00], [0.15, 0.50, 1.0], [0.15, 0.50, 1.0], mu_core):
        runs.append(dict(route="C", mode="equity", gA=gA, kappa=0.0,
                         tau_K=tau, theta=theta, mu=mu, design="universal",
                         phi_max=0.65, univ_rate=0.30))
    return runs


def binding_gate(r, omega_min, minC, cmin, ledger_gap_max):
    if omega_min < OMEGA_TOL:
        return "omega"
    if minC < cmin - 1e-12:
        return "econ"
    if r["debt_crash"]:
        return "debt"
    if r["social_crash"]:
        return "social"
    if ledger_gap_max > 1e-8:
        return "ledger"
    return "none"


def run_one(cfg):
    kw = dict(FIXED)
    kw.update(dict(
        financing_mode=cfg["mode"], gA=cfg["gA"], mu_TM=cfg["mu"],
        phi_max=cfg["phi_max"], transfer_design=cfg["design"],
        univ_rate=cfg["univ_rate"] if not np.isnan(cfg["univ_rate"]) else 0.30,
        tau_K=cfg["tau_K"], theta=cfg["theta"],
        approp_rate=cfg["kappa"]))
    p = M.ChinaParams(**kw)
    r = M.simulate_china(p)

    LS = float(p.LS)
    cmin = float(r["Cmin"])
    omega_min = float(r["omega_min"])
    minC = float(r["minC"])
    ledger_gap_max = float(r["ledger_gap_max"])

    # ---- coverage metrics ----
    recip_end = float(r["tm_recipients_end"])
    coverage_end = recip_end / LS  # recipients / labor force
    if cfg["design"] == "universal":
        tm_need_end = p.univ_rate * p.w * LS
        tm_end = float(r["TM"][-1])
        cov_pop_end = float(np.clip(tm_end / tm_need_end, 0.0, 1.0))
        cov_metric = cov_pop_end
    else:
        cov_pop_end = coverage_end
        cov_metric = coverage_end

    TM_end = float(r["TM"][-1])
    cash_per_recip = TM_end / recip_end if recip_end > 1e-12 else 0.0
    adequacy = cash_per_recip / cmin  # per-capita transfer vs survival floor

    stress_peak = float(r["stress_peak"])

    # ---- gates ----
    l1_social_pass = not bool(r["social_crash"])
    l2_pass_main = (omega_min >= OMEGA_TOL) and (cov_metric >= CCOV_MAIN)
    l2_pass_alt = (omega_min >= OMEGA_TOL) and (cov_metric >= CCOV_ALT)
    # L2b adequacy gate: headcount/population coverage AND per-capita cash >= floor
    l2b_pass = (l2_pass_main and adequacy >= 1.0 - 1e-12)
    l3_pass = ((minC >= cmin - 1e-12) and (omega_min >= OMEGA_TOL)
               and (cov_metric >= CCOV_MAIN)
               and not bool(r["social_crash"]) and not bool(r["debt_crash"]))

    # L4 rupture index: joint of consumption floor, pressure excess, uncovered share
    shortfall = max(0.0, 1.0 - minC / cmin)
    stress_excess = max(0.0, stress_peak / STRESS_THRESH - 1.0)
    uncovered = max(0.0, 1.0 - cov_metric)
    rupture = float(max(shortfall, stress_excess, uncovered))
    l4_pass_20 = rupture <= 0.20
    l4_pass_50 = rupture <= 0.50

    # Hidden-pressure flag: L1 social gate passes (no crash), but consumption below
    # floor inside the cash-covered population -> pressure not visible to stress gate.
    hidden_pressure = bool(l1_social_pass and minC < cmin - 1e-12)

    gate = binding_gate(r, omega_min, minC, cmin, ledger_gap_max)

    A_end = float(r["A_t_arr"][-1])
    GDP_end = float(r["GDP"][-1])
    row = dict(
        agent="con_legitimacy", route=cfg["route"], financing_mode=cfg["mode"],
        gA=cfg["gA"], tau_K=cfg["tau_K"], theta=cfg["theta"],
        theta_eff=float(r["theta"]), kappa=cfg["kappa"], mu_TM=cfg["mu"],
        phi_max=cfg["phi_max"], phi_base=FIXED["phi_base"], resp=FIXED["resp"],
        transfer_design=cfg["design"], univ_rate=(np.nan if np.isnan(cfg["univ_rate"])
                                                    else cfg["univ_rate"]),
        transfer_leakage=FIXED["transfer_leakage"],
        coverage_omit=FIXED["coverage_omit"],
        flight_tau=FIXED["flight_tau"], flight_theta=FIXED["flight_theta"],
        tax_capture_erosion=FIXED["tax_capture_erosion"],
        eta=FIXED["eta"], eta_theta=FIXED["eta_theta"],
        theta_max=FIXED["theta_max"], gov_loss=FIXED["gov_loss"],
        dCap=FIXED["dCap"], B_gov0=FIXED["B_gov0"], land0=FIXED["land0"],
        transition_years=FIXED["transition_years"],
        phase2_success=bool(r["phase2_success"]),
        Omega_min=omega_min, minC=minC, binding_gate=gate,
        debt_crash=bool(r["debt_crash"]), social_crash=bool(r["social_crash"]),
        ledger_gap_max=ledger_gap_max,
        A_end_over_GDP=A_end / GDP_end, B_end_over_GDP=float(r["debt_ratio_end"]),
        # ---- required legitimacy record ----
        L1_social_pass=bool(l1_social_pass),
        L2_coverage_pass=bool(l2_pass_main),
        L2_coverage_pass_90=bool(l2_pass_alt),
        L2b_adequacy_pass=bool(l2b_pass),
        L3_combined_pass=bool(l3_pass),
        L4_rupture=rupture, L4_pass_20=bool(l4_pass_20), L4_pass_50=bool(l4_pass_50),
        coverage_end=coverage_end, coverage_pop_end=cov_pop_end,
        coverage_metric=cov_metric, stress_peak=stress_peak,
        stress_end=float(r["stress_end"]),
        minC_over_Cmin=minC / cmin,
        cash_per_recip=float(cash_per_recip), adequacy=float(adequacy),
        hidden_pressure=hidden_pressure,
        tm_recipients_end=recip_end, TM_end=TM_end,
        Urem_end=float(r["Urem_end"]),
        ledger_ok=bool(r["ledger_ok"]),
        debt_ratio_max=float(r["debt_ratio_max"]),
        h_debt_ratio_max=float(r["h_debt_ratio_max"]),
        phase2_success_gross=bool(r["phase2_success_gross"]),
    )
    return row


def main():
    t0 = time.time()
    runs = build_runs()
    log("P5 legitimacy grid: %d runs" % len(runs))
    rows, failures = [], []
    n_err = 0
    for i, cfg in enumerate(runs):
        try:
            row = run_one(cfg)
        except Exception:
            n_err += 1
            log("ERROR run %d/%d: %s" % (i + 1, len(runs), cfg))
            log(traceback.format_exc())
            failures.append(dict(route=cfg["route"], gA=cfg["gA"], kappa=cfg["kappa"],
                                 tau_K=cfg["tau_K"], theta=cfg["theta"], mu=cfg["mu"],
                                 design=cfg["design"], error="exception"))
            continue
        rows.append(row)
        if row["binding_gate"] != "none" or not row["phase2_success"]:
            failures.append(row)
        if (i + 1) % 100 == 0:
            log("progress %d/%d (%.1fs)" % (i + 1, len(runs), time.time() - t0))

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT_DIR, "legit_grid.csv"), index=False)

    # ---- frontier: minimal passing control per route/design/gA ----
    control = {"A": "kappa", "B": "tau_K", "C": "theta"}
    fr = []
    for (route, design, gA), sub in df.groupby(["route", "transfer_design", "gA"]):
        for gate, col in [("L1", "L1_social_pass"), ("L2", "L2_coverage_pass"),
                          ("L2b", "L2b_adequacy_pass"), ("L3", "L3_combined_pass"),
                          ("L4_20", "L4_pass_20")]:
            ok = sub[sub[col]]
            if len(ok):
                cvar = control[route]
                val = float(ok[cvar].min())
            else:
                val = np.nan
            fr.append(dict(route=route, design=design, gA=gA, gate=gate,
                           min_control=val, n_pass=int(sub[col].sum()),
                           n_total=len(sub)))
    frontier = pd.DataFrame(fr)
    frontier.to_csv(os.path.join(OUT_DIR, "frontier.csv"), index=False)

    # ---- failures: every row that fails L3 or phase2 ----
    fail_df = pd.DataFrame(failures)
    fail_df.to_csv(os.path.join(OUT_DIR, "failures.csv"), index=False)

    # ---- ledger assertion ----
    ledger_max = float(df["ledger_gap_max"].max())
    log("ledger_gap_max over grid = %.3e (must be <=1e-8)" % ledger_max)
    assert ledger_max <= 1e-8, "ledger closure broken"

    # ---- summary log ----
    for gate, col in [("L1", "L1_social_pass"), ("L2", "L2_coverage_pass"),
                      ("L2b", "L2b_adequacy_pass"), ("L3", "L3_combined_pass"),
                      ("L4_20", "L4_pass_20"), ("L4_50", "L4_pass_50")]:
        n = int(df[col].sum())
        log("%s pass: %d/%d (%.1f%%)" % (gate, n, len(df), 100.0 * n / len(df)))
    log("hidden_pressure rows: %d/%d" % (int(df["hidden_pressure"].sum()), len(df)))
    log("exceptions: %d; elapsed %.1fs" % (n_err, time.time() - t0))

    # ---- params.json ----
    params = dict(
        generated_at=datetime.now().isoformat(),
        fixed=FIXED,
        grids=dict(
            gA=[0.145, 0.30, 0.60, 1.00, 1.50],
            mu=[0.30, 0.50, 0.80],
            A_kappa=[0.0, 0.25, 0.50, 0.75, 1.0],
            B_tau_K=[0.0, 0.25, 0.50, 0.75, 1.0],
            C_tau_K=[0.0, 0.15, 0.50, 0.75, 1.0],
            C_theta=[0.0, 0.15, 0.50, 0.75, 1.0]),
        thresholds=dict(CCOV_MAIN=CCOV_MAIN, CCOV_ALT=CCOV_ALT,
                        STRESS_THRESH=STRESS_THRESH),
        gate_definitions={
            "L1": "not social_crash (P4 stress/social_crash gate).",
            "L2": "Omega_min>=1 AND coverage_metric>=CCOV_MAIN.",
            "L2b": "L2 AND per-capita cash/recipient >= Cmin (adequacy gate).",
            "L3": "minC>=Cmin AND Omega_min>=1 AND coverage_metric>=CCOV_MAIN "
                  "AND no social/debt crash.",
            "L4": "rupture=max(1-minC/Cmin, stress_peak/thresh-1, 1-coverage); "
                  "pass if rupture<=0.20 (strict) / <=0.50 (lenient).",
            "hidden_pressure": "L1 passes but minC<Cmin: social gate misses "
                  "below-floor consumption inside the cash-covered group."},
        n_runs=len(df), n_errors=n_err, ledger_gap_max=ledger_max)
    with open(os.path.join(AGENT_DIR, "params.json"), "w", encoding="utf-8") as f:
        json.dump(params, f, ensure_ascii=False, indent=2)

    log("DONE outputs in %s" % OUT_DIR)
    LOG_FH.close()


if __name__ == "__main__":
    main()

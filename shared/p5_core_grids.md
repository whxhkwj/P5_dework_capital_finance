# P5 Core Grids and Output Schema (shared, 2026-12-22)

All agents: read `../P5_model_spec.md` and `../P5_research_protocol.md` first.
Engine copy: `agents/<agent>/engine/china_macro_model_p5.py`.
Use `chi_endog=False`, `sCap=0`, `trans_share=1`, `ration_finance=True`, `T=80`.
Unspecified parameters stay at P5 engine defaults (P4 baseline where applicable).

## Core grids for main Agents (each main Agent runs A+B+C all)
- gA_core = [0.10, 0.145, 0.30, 0.60, 1.00, 1.50]
- mu_core = [0.30, 0.50, 0.80]
- phi_max_core = [0.50, 0.65, 0.80]
- tau_core = [0.0, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 1.0]
- theta_core = [0.0, 0.15, 0.30, 0.50, 0.75, 1.0]

### A (exogenous kappa diagnostic)
- existing transfer: gA_core × kappa [0,0.25,0.50,0.75,1.0] × mu_core × phi_max_core.
- universal design: gA_core × kappa [0,0.25,0.50,0.75,1.0] × mu_core × univ_rate [0.2,0.3,0.4].
  (for universal set `phi_max=0.65` fixed; record it)
- `financing_mode='kappa'`, `tau=0.15`.

### B (capital income tax)
- existing transfer: gA_core × tau_core × mu_core × phi_max_core; `financing_mode='tax'`, theta=0.
- universal subset: gA [0.10,0.30,0.60,1.00] × tau [0,0.25,0.50,0.75,1.0] × mu [0.30,0.50,0.80] × univ_rate=0.30.
- Must include tau=1.0 at every gA, mu, phi_max in existing grid.

### C (capital tax + public equity)
- existing transfer: gA [0.145,0.30,0.60,1.00,1.50] × tau_core × theta_core × mu_core × phi_max=0.65.
- universal subset: gA [0.30,0.60,1.00] × tau [0.15,0.30,0.50,1.0] × theta [0.15,0.50,1.0] × mu_core × univ_rate=0.30.
- Must include corners (tau=1,theta=1), (tau=1,theta=0), (tau=0,theta=1), (tau=.15,theta=1).

## Required CSV columns (at minimum)
`agent,route,financing_mode,gA,tau_K,theta,theta_eff,kappa,mu_TM,phi_max,phi_base,resp,transfer_design,univ_rate,transfer_leakage,coverage_omit,flight_tau,flight_theta,tax_capture_erosion,eta,eta_theta,theta_max,gov_loss,dCap,B_gov0,land0,transition_years,phase2_success,Omega_min,minC,binding_gate,debt_crash,social_crash,ledger_gap_max,A_end_over_GDP,B_end_over_GDP`

`binding_gate`: `omega` if Omega_min<1; else `econ` if minC<Cmin; else `debt` if debt_crash; else `social` if social_crash; else `ledger` if ledger_gap_max>1e-8; else `none`.

## Required deliverables per agent
- `outputs/*.csv` (all grid rows; do not drop failures)
- `outputs/frontier.csv` or `summary.csv` (min pass tau/kappa/theta by gA, etc.)
- `figs/*.png` (at least 2: frontier/heatmap and failure-gate map; 150 dpi)
- `logs/run.log`
- `params.json`
- `report.md` (key tables/findings/failures, ledger check)
- `SHA256SUMS.txt` (hash all scripts, CSV, figures, report, log)

## Independence
Main agents must not read other main agents' outputs or constraint agents' outputs. Use only shared spec/engine/P4 snapshot. Constraint agents must not read main agents' final reports; use own engine copy.

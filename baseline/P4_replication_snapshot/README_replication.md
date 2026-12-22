# P4 replication package (Plan A: net-cost coverage)

This package reproduces every table and figure of the paper. Tested with Python 3.12.11, NumPy 1.26.4, and Matplotlib 3.11.0 (other Python 3 versions with NumPy/Matplotlib should also work); it uses no external data, network access, or random numbers. All scripts resolve paths relative to their own location, so they can be run from any directory.

Run from the package root:

    python3 china_macro_model_p4.py          # built-in parity and accounting checks
    python3 run_p4_model_zoo.py             # outputs/p4_zoo_ceiling.csv, p4_zoo_gA_grid.csv, p4_zoo_passset.csv (main Table 4, main Figure 1; pass-set note to main Table 4)
    python3 run_p4_kappa_frontier.py        # outputs/p4_e3_kappa_surface.csv (main Table 5 and Supplementary Table S1; data for main Figures 2-3; figures rendered by `make_p4_figures.py`)
    python3 run_p4_highspeed_frontier.py    # outputs/p4_e7_highspeed_frontier.csv (main Table 5, main Figure 2)
    python3 run_p4_sensitivity.py           # outputs/p4_e4_sensitivity.csv (Supplementary Table S2, Supplementary Figure S1)
    python3 run_p4_bridge.py                # outputs/p4_e6_bridge.csv (Supplementary Table S3)
    python3 run_p4_alt_calibration.py       # outputs/p4_e8_alt_calibration.csv (Supplementary Table S7)
    python3 run_p4_highga.py                # outputs/p4_e1_highga_finance.csv, p4_e2_approp_star_finance.csv
    python3 run_p4_accounting_robustness.py # outputs/p4_e9_accounting_robustness.csv (Supplementary Table S5, Supplementary Appendix SC)
    python3 run_p4_L438_backsource.py       # outputs/p4_L438_backsource.csv (fine-grid coverage back-source, main Section 7.4)
    python3 run_p4_L523_accounting.py       # reads p4_e9_accounting_robustness.csv; writes outputs/p4_L523_accounting_gaps.csv (main Section 9)
    python3 run_p4_diagnostics.py           # outputs/p4_v44_diagnostics.csv (v4.4 boundary diagnostics: infeasible corners, fine-grid kappa*, M1 gate)
    python3 run_p4_muTM_sensitivity.py      # outputs/p4_muTM_sensitivity.csv, p4_muTM_passset.csv, figures/fig_muTM_sensitivity.{pdf,png} (main Table 6, Supplementary Figure S2)
    python3 make_p4_figures.py              # figures/fig1..fig5 (.pdf vector and .png 300 dpi); SI Figure S2 is written by run_p4_muTM_sensitivity.py

The bundled `outputs/` and `figures/` are the results of these scripts.

Definition 2 of the paper uses net-cost coverage: `Omega_t = A_avail_t / B_net_t`, with `A_avail_t = kappa * Y_t` on the GDP base and `B_net_t = es_fiscal_t + w_W * EW_t + TM_t`, where state-enterprise own output `Y^S_t` and soft credit are netted out of the statutory bill. The model's `phase2_success` flag implements this criterion (Omega_t >= 1 for all t >= 1, consumption floor, no debt crash, no social-pressure crash). The previous gross-bill criterion against total output `kappa * Y^tot_t / B_t` is retained as `phase2_success_gross` and is used only by `run_p4_accounting_robustness.py`, which decomposes the headline frontier into the four combinations of gross/net bill and `Y^tot`/`Y` base (Supplementary Table S5).

`run_p4_model_zoo.py` reports the main-grid critical speeds as first-failure thresholds: a 0.001-step scan on [0.001, 1.0] locates the first pass-to-fail bracket and 24 bisection iterations refine it, so no monotonicity is assumed; the 1.5 test limit is checked separately for models that pass at 1.0. The full pass sets on [0.001, 1.5] at a 0.001 step are in `outputs/p4_zoo_passset.csv`: model M3 (mixed regime at kappa = 0.50) passes 0.001-1.153, fails 1.154-1.316 (a coverage-bound window, Omega_min = 0.976 at g_A = 1.20, period 5), and passes again 1.317-1.50; it therefore reaches the 1.5 test limit. Model M2 (workfare only) passes 0.001-0.404, fails 0.405-0.433, re-enters 0.434-0.440, and fails again from 0.441. Model M3b (mixed regime at kappa = 0.55) and, at the baseline transfer conversion mu_TM = 0.50, model M4 (pure transfers at kappa = 0.50) pass every speed up to 1.5; at mu_TM = 0.30 the pure-transfer channel fails the consumption floor at tau = 1 (minimum consumption 0.2501 < 0.30) even at kappa = 1.0, and recovers for mu_TM >= 0.40.

`run_p4_highspeed_frontier.py` computes the frontier on a 23-speed grid through g_A = 1.50 and its envelope: (0.5755, 0.5432, 0.5122, 0.4794, 0.4465) at tau = 0, 0.25, 0.50, 0.75, 1.00 over the full range, and (0.5451, 0.5142, 0.4832, 0.4523, 0.4214) on the main grid g_A <= 1.0. The v4.2 release is documentation-only: abstract, cover letter, and calibration-source notes are clarified; the model, scripts, CSV outputs, and figures are unchanged from v4.1. The v4.3 release is a structure-only main-manuscript/Supplementary Material split: main-text tables are renumbered 1-6 and figures 1-4, supplementary tables S1-S7 and figures S1-S2; model, scripts, CSV outputs, and figures are unchanged from v4.2.

`run_p4_bridge.py` measures the residual gap of the mixed regime at kappa = 0.50: the gap is zero at every tested speed from 0.56 to 1.0 (so the on-demand bridge is never drawn), and at g_A = 1.20 the gap is 0.0163 of GDP in period 5, which a 2 percent on-demand draw closes (Omega_min = 1.000).

`china_macro_model_p4.py` loads the read-only engine in `engine/double_task_sim_unified.py`; `run_p4_highga.py` documents the tax-erosion invariance reported in the limitations section.
## V4 increments (2026-12-21)
- `run_p4_muTM_sensitivity.py`: sensitivity to the transfer-consumption conversion
  rate mu_TM over 0.30-0.80 (tau=0.50 headline mixed regime); writes
  `outputs/p4_muTM_sensitivity.csv`, `outputs/p4_muTM_passset.csv`, and
  `figures/fig_muTM_sensitivity.{png,pdf}`. Run logs in `v4_run_logs/`.
- `run_p4_L438_backsource.py`: 0.002-step fine grid around the coverage trough near
  g_A=0.89-0.90; writes `outputs/p4_L438_backsource.csv`.
- `run_p4_L523_accounting.py`: same-base and cross-base gross/net accounting gaps;
  reads `outputs/p4_e9_accounting_robustness.csv` and writes
  `outputs/p4_L523_accounting_gaps.csv`.
- Baseline alignment: before adding increments, `run_p4_kappa_frontier.py` regenerates
  `p4_e3_kappa_surface.csv` byte-for-byte (SHA-256
  9310c83c3970aece4b6d6ddca42b535599e64e2e3e4cb236965a6dd96b8b615e).

## V4.3 release note (2026-12-21)
- Structure-only split of the v4.2 manuscript into a main manuscript and separate Supplementary Material. Main-text tables: 1-6; main figures: 1-4; supplementary tables: S1-S7; supplementary figures: S1-S2; appendices SA-SE.
- This README_replication.md is the only changed file in the replication package; all model scripts, engines, CSV outputs, figure files, and run logs are byte-identical to v4.2.
- GitHub release tag: `v2026-12-21-v4.3`.


## V4.4 release note (2026-12-22)
- R7-confirmed text/metadata fixes only: no model, parameter, numerical result, or experimental logic change. The model, engine, and all pre-existing CSV outputs are unchanged in values.
- Regenerated main Figures 1, 2, 4 and Supplementary Figure S1: neutral titles/suptitles, removal of the duplicate baseline label in Figure 1, and complete tau=0/tau=0.5 legends in Figure S1(a); alt text and captions updated accordingly.
- Added `run_p4_diagnostics.py` and `outputs/p4_v44_diagnostics.csv` for the R7-requested boundary diagnostics (six infeasible sensitivity corners, fine-grid kappa* points, and the M1 employment-share knife edge).
- Removed the obsolete prior-round environment-record file; no script or data file referenced it.
- Release tag: `v2026-12-21-v4.4`.

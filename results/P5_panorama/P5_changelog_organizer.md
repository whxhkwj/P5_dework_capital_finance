# P5 Organizer Changelog and Reconciliation Notes

Date: 2026-12-22

## 1. Engine path fix (kappa mode)

- Root engine: `/home/user/p2_work/P5_work_20261222/engine/china_macro_model_p5.py`
- Old SHA-256: `58c389a811f09670a15e1c1cbf31ddb97bc59fa90fe53f41b0fa99079f48b358`
- New SHA-256: `b3acf68d193d8e98a78fcc8fe005b830d767542342045a1c1998bc76f0833951`
- Change: in `financing_mode='kappa'`, `ration_budget = appr_t * _bbase` instead of `par.approp_rate * _bbase`, so `approp_rate_path` propagates consistently into `general_resource`.
- Verification: P4 parity max abs diff `3.553e-15`; dework smoke `ES=EW=0`, `ledger_gap_max=0`; smoke grid unchanged.
- Copies: `main_1`, `main_3`, `con_capexit`, `con_fiscal`, `con_transition`, `con_legitimacy`, and the root engine are on `b3acf68d...`; `main_2`, `con_delivery`, `con_expropriation` remain on the old hash but do not use `approp_rate_path` (constant `approp_rate` only), so their numerical outputs are identical for their experiments. `con_transition` applied the fix explicitly.
- Root validation log and smoke CSV hashes are unchanged after rerun:
  - `logs/p5_engine_validation.txt`: `c786cf820a0ab8b504ace7183be4ea202a93849c10634f0e31a988c3f32f94c9`
  - `shared/p5_smoke_grid.csv`: `4c78ceac258688ad67ffe46ea0a31901907ea7c10e9a08bb9d4ab09804673aff`

## 2. Main-grid reconciliation

- `main_2` and `main_3` are cell-for-cell identical on A (540), B (654), C (1098) for `phase2_success`, `Omega_min`, `minC`, `ledger_gap_max`, `A_end_over_GDP`, `B_end_over_GDP` (0 mismatches; max abs diff 0.0).
- `main_1` is identical on all 2,292 common core cells. Its C table has 1,106 rows because of 6 duplicate-key rows and 2 additional `theta=1, tau_K=.15` corner probes at `gA=.3` and `gA=1.0` (both pass; `Omega_min=2.505` and `~2.205`). The canonical core grid uses the 2,292 unique main_2 cells; the two extra probes are in `corner_probes_main1_extra.csv`.
- `main_1` total 2,300 rows / 845 passes; canonical 2,292 / 837 passes. No numerical conflict.

## 3. Reporting caveats found during audit

- Several main-agent threshold tables take the minimum over `phi_max`; this report's baseline slices state `phi_max=.65` explicitly. Example: B route at `mu=.8`, `gA=.3` passes at `tau=.5` with `phi=.65`, but at `phi=.5` it passes at `tau=.4` because a lower generosity cap lowers the bill.
- `corner_summary.csv` in the panorama was regenerated with `phi_max=.65` filter after an initial draft accidentally included `phi=.5`.
- `con_transition`: the legacy P4 field `early_collapse` is true for all 180 runs because de-work mechanically lowers the market employment share; P5 `phase2_success` intentionally does not use that legacy gate. It is not a new failure.
- `con_delivery`: `B_gov/Y` can exceed `dCap=.73` in early windows for universal schemes (`max=.7721`); `debt_crash` is flagged in 291 rows (only 3 are the binding gate), all failing rows. No success row violates the debt cap.
- `B_net_arr[0]=0` while `TM[0]>0` is the P4 initial-timing convention; ledger comparisons use `t>=1`; `ledger_gap_max=0` everywhere.
- `con_fiscal`: `debt_crash` 27 rows includes 9 weak anchors already blocked by omega; 18 rows have debt as binding gate. Both are preserved.
- All agent CSVs have `ledger_gap_max=0`, except transition `1.11e-16`; all ≤1e-8.

## 4. Canonical synthesis artifacts

- `results/P5_panorama/unified_core_grid.csv`: 2,292 rows, 837 passes.
- `results/P5_panorama/cross_agent_audit.csv`: audit table.
- `results/P5_panorama/anchor_recomputation.csv`: 9 independent root-engine anchors.
- `results/P5_panorama/stacked_stress_grid.csv`: 456 organizer runs, joint constraints.
- `results/P5_panorama/stacked_transition_grid.csv`: 150 organizer transition runs under mild/moderate stack.
- `results/P5_panorama/figs/`: 6 summary figures.
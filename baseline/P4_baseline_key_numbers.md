# P4 Baseline Key Numbers (read-only baseline for P5)

P4 frozen v4.4 SHA-256: `4e7f5925b64251dca05d4d7c78b2b717a386540f62d035b77c4eba45edbb70ca`
P4 snapshot: `baseline/P4_replication_snapshot/`; hash lock: `baseline/P4_hash_lock.txt`.

## Why P4 is not P5 baseline
- P4 M4 (`trans_share=1`) still has `sCap=.12`, `ES_end=.12`, `EW_end=0`, `tmrec_end=.88` (see `outputs/p4_zoo_ceiling.csv`). P5 requires `sCap=0, ES=0, EW=0, trans_share=1`.
- P4 `kappa` is an exogenous claim (`ration_budget=κY`), not a capital tax/equity dividend; `tax` and `levy` remain separate in general budget.
- P4 has no capital accumulation, no factor-ownership distribution; `κ` is not modeled as AI-capital profit tax; after-tax capital income is not distributed/reinvested; no feedback from capital formation/share/valuation (P4 manuscript L473).

## P4 pure-transfer reference (not P5 result)
At P4 `sCap=.12`, `trans_share=1`, `mu_TM=.50`, `phi_base=.15`, `phi_max=.65`, `resp=.50`:
- `kappa*(gA=.10/.145/.30/.60/1.00) = .2727/.3151/.3788/.4092/.4214` (source: `p4_e3_kappa_surface.csv`, tau=1.0 rows).
- `minC_at_star=.3645`, `ES_end=.12`, `EW_end=0`.

## P4 corner warnings relevant to P5
- `p4_muTM_sensitivity.csv`: at `mu_TM=.30`, pure transfer (`sCap=.12`) fails even at κ=1 (`minC=.2501 < .30`); at `mu_TM=.40`, `minC=.3073` (barely pass).
- `p4_v44_diagnostics.csv`: at `resp=.25` or `phi_max=.50`, pure transfer fails at κ=1 (`minC=.2545` / `.2985`).
- P4 pure transfer still includes 12% ES; removing ES will tighten the consumption floor. P5 must identify whether Ω/coverage or minC binds first.

## P5 engine parity baseline
`engine/china_macro_model_p5.py` in `financing_mode='kappa'`, `sCap=.12`, `trans_share=.5`, `ration_finance=True`, `approp_rate=.5`, `tau=.15` reproduces P4 to max abs diff `<=3.6e-15` (see `logs/p5_engine_validation.txt`).

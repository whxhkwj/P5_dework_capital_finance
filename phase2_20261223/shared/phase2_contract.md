# Phase 2 Shared Contract

- Spec: `../P5_phase2_spec.md`
- Audit: `../P5_phase1_audit.md`
- Mandatory zoo schema header: `shared/phase2_zoo_schema.csv`
- Every agent must write `outputs/zoo_rows.csv` with exactly those columns, plus `outputs/model_grid.csv`, `outputs/paths.csv`, `outputs/failures.csv`, `figs/*.png`, `logs/run.log`, `params.json`, `report.md`, `SHA256SUMS.txt`.
- All agents must include route A/B/C comparison rows in `zoo_rows.csv`; D only required for buyout/politics.
- Phase 1 frozen files are read-only. Do not edit outside your own `agents/<name>/` directory.

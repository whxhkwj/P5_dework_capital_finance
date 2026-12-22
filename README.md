# P5: 去工作化配给与资本融资

This repository documents the P5 research workspace on **full de-working (sCap=0, ES=EW=0) + capital-side financing**. It contains the Phase 1 reduced-form panorama and the Phase 2 structural model zoo, plus a canonical evaluation layer. It is a research result package, not a submitted manuscript.

## Research question

After AI displaces labor, can a no-work transfer system be financed by:

- **A**: exogenous appropriation κ (diagnostic baseline);
- **B**: capital income tax τ^K;
- **C**: capital income tax + public equity / appropriability θ, with θ→1 as the terminal benchmark.

The hard target is `sCap=0`, `ES=0`, `EW=0`, all transfers in cash/social dividend, and `τ^K` / `θ` allowed to approach and reach 1. Transition paths, delivery capacity, debt, governance, capital mobility and political constraints are evaluated separately and jointly.

## Key definitions

- **De-working**: `sCap=0`, `ES=0`, `EW=0`, `trans_share=1`.
- **Effective public claim**: `claim_eff = 1 - (1-τ_K)(1-θ) = τ_K + θ(1-τ_K)`. This is a union, not a sum above 1. `T_dual (τ=1,θ=1)` has `claim_eff=1`; under after-tax equity it has zero equity dividend and is an accounting limit, not a separate regime.
- **Consumption floor**: canonical `minC_ratio = min_t C_t / C_floor`; passes if `>=1`. Do not compare raw `minC` across agents (some report C/GDP, some report C/Cmin).
- **Status**: `feasible_structural` = model's `viable=True` + `Omega_min>=1` + `minC_ratio>=1`; `accounting_only` = `phase2_success=True` but not structurally viable; otherwise `infeasible`. Model-specific gates remain in `binding_gate`.

## Layout

- `P5_model_spec.md`, `P5_research_protocol.md`: Phase 1 model/accounting rules.
- `engine/china_macro_model_p5.py`: Phase 1 shared engine.
- `results/P5_panorama/`: Phase 1 panorama (A/B/C + constraints + transition).
- `phase2_20261223/`: Phase 2 structural model zoo.
  - `agents/p2_capital/`: endogenous AI capital, investment and relocation.
  - `agents/p2_buyout/`: public ownership / buyout / national wealth fund transition.
  - `agents/p2_global/`: two-region capital mobility, unilateral/coordination/control.
  - `agents/p2_delivery/`: universal vs existing transfers, μ/φ/leakage.
  - `agents/p2_politics/`: transition speed, sequencing, lags, political-economy gates.
  - `results/Phase2_one_page_judgment.md`: Phase 2 one-page judgment.
  - `results/canonical/`: canonical evaluation layer.
- `baseline/`: P4 baseline hash lock and key numbers.

## Canonical evaluation

Run:

```bash
python3 phase2_20261223/scripts/build_canonical_evaluation.py
```

This produces `phase2_20261223/results/canonical/` without modifying agent outputs:

- `Phase2_model_zoo_canonical.csv` (4,234 rows)
- `Phase2_terminal_canonical.csv` (56 terminal rows)
- `Phase2_T_dual_audit.csv` (11 T_dual rows, with `tax_equivalent` / `equity_equivalent` classification)
- `CANONICAL_EVALUATION_CN.md` / `CANONICAL_EVALUATION.md`

Main canonical columns: `minC_ratio`, `minC_floor_pass`, `claim_eff`, `terminal_canonical`, `regime_role`, `eval_status`, `dual_impl_class`.

## Headline findings

1. **Ideal upper bound**: with `q=1`, no governance loss and full capture, `τ=1` or `θ=1` gives `A_end/GDP=1`; this is an accounting limit, not a claim that the economy automatically reaches it.
2. **Real frictions**: Phase 2 structural models yield `A_end/GDP ≈ 0.3–0.9` because of administration, relocation and governance losses. `θ=1` is conditionally feasible under low friction/coordination/low mobility, high delivery conversion (`μ≥0.8`), credible slow buyout and high governance efficiency; base/high friction remains blocked.
3. **Phase 1's “θ=1 and τ=1 is extra fragile”** was largely an artifact of adding `flight_tau` and `flight_theta` inside one `q`. Structural models do not reproduce that double collapse; `T_dual` behaves like `T_tax` in capital/global models and like `T_equity` in buyout models. This motivates retiring `T_dual` as a ranking regime.
4. **No free lunch**: `T_tax` reduces investment/capital; `T_equity` requires governance and buyout credibility; `T_mixed` preserves capital but yields lower public revenue; `T_buyout` moves cost into the transition. No terminal dominates in all models.
5. **Transition**: only low-friction cases have a visible schedule; 5-year buyout is fast but presses debt/inflation limits, 10–20 year mixed/tax-first is slower but more stable. Base/high friction has no viable schedule in the current model range.

## Caveats

- This is a model zoo with **declared scenarios**, not estimated structural parameters.
- `viable` is model-specific; `phase2_success` is the accounting layer. Read both plus `binding_gate`.
- The current model still abstracts from some real-world mechanisms (full portfolio choice, inflation/monetization details, microfoundations of public-fund governance); those are next-step extensions, not hidden assumptions.
- No manuscript or journal submission is included. Phase 1/P4/P3 source files are untouched.

## Reproducibility

Each agent directory has its own `report.md`, `params.json`, `outputs/`, `figs/`, `logs/`, `SHA256SUMS.txt`. The Phase 2 summary builder and audit are in `phase2_20261223/scripts/`. Canonical evaluation only reads CSVs and rewrites files under `results/canonical/`.

## Status

- Phase 1 panorama: complete.
- Phase 2 structural model zoo: complete.
- Canonical evaluation: added 2026-12-23.
- Manuscript / submission: not started.
#!/usr/bin/env python3
"""Build a unit-free canonical evaluation table for P5 Phase 2.

The Phase 2 agents use different raw definitions for `minC` and for the
accounting meaning of the `T_dual` (tau=1, theta=1) corner.  This script does
not change any agent output.  It adds a common evaluation layer:

  * minC_ratio = minimum consumption / consumption floor (>= 1 passes)
  * claim_eff  = 1 - (1 - tau_K) * (1 - theta)  (effective public claim on
    capital income, under the common after-tax equity convention)
  * T_dual is mapped to T_public_full and flagged as an accounting-limit row,
    not a separate policy regime.
  * dual_impl_class records whether a model's T_dual behaves like T_tax,
    T_equity, or neither on the common outcome vector.

Outputs are written under results/canonical/.
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = RES / "canonical"
OUT.mkdir(parents=True, exist_ok=True)

CMIN_FLOOR = 0.30
DEBT_CAP = 0.73
EPS = 1e-9


def _num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


def add_canonical_cols(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["tau_K"] = _num(out["tau_K"])
    out["theta"] = _num(out["theta"])
    out["minC_raw"] = _num(out["minC"]) if "minC" in out.columns else np.nan

    # Canonical consumption-floor ratio.  Prefer the already-normalised columns.
    if "consumption_floor_ratio" in out:
        ratio = _num(out["consumption_floor_ratio"])
        src = pd.Series("consumption_floor_ratio", index=out.index)
    else:
        ratio = pd.Series(np.nan, index=out.index)
        src = pd.Series("", index=out.index)
    if "C_min_over_Cmin" in out:
        alt = _num(out["C_min_over_Cmin"])
        need = ratio.isna() & alt.notna()
        ratio = ratio.where(~need, alt)
        src = src.where(~need, "C_min_over_Cmin")
    # Fallback: treat raw minC as a consumption/GDP level and divide by floor.
    need = ratio.isna() & out["minC_raw"].notna()
    ratio = ratio.where(~need, out["minC_raw"] / CMIN_FLOOR)
    src = src.where(~need, "minC_raw/0.30")

    out["minC_ratio"] = ratio
    out["minC_ratio_source"] = src
    out["minC_floor_pass"] = out["minC_ratio"] >= 1.0 - EPS
    out["minC_ratio_capped"] = out["minC_ratio"].clip(upper=2.0)

    # Common public-claim convention: public ownership of theta and tax at tau
    # on the remaining private share -> union of claims, never double-counted.
    out["claim_eff"] = 1.0 - (1.0 - out["tau_K"]) * (1.0 - out["theta"])
    out["tax_claim_share"] = out["tau_K"]
    out["equity_dividend_share_aftertax"] = out["theta"] * (1.0 - out["tau_K"])
    out["equity_base"] = "after_tax"

    if "A_end_over_GDP" in out:
        out["A_end_over_GDP"] = _num(out["A_end_over_GDP"])
        out["realization_gap"] = out["claim_eff"] - out["A_end_over_GDP"]
        out["A_realized_over_claim"] = out["A_end_over_GDP"] / out["claim_eff"].replace(0, np.nan)

    out["omega_pass"] = _num(out["Omega_min"]) >= 1.0 - EPS
    if "debt_end_over_GDP" in out:
        debt = _num(out["debt_end_over_GDP"])
        out["debt_pass"] = debt <= DEBT_CAP + EPS
    else:
        out["debt_pass"] = np.nan
    out["accounting_pass"] = out["phase2_success"].astype(str).str.lower().isin(["true", "1"])
    out["structural_viable"] = out["viable"].astype(str).str.lower().isin(["true", "1"])

    term = out["terminal"].astype(str)
    out["terminal_canonical"] = term.replace({"T_dual": "T_public_full"})
    out["regime_role"] = np.where(term.eq("T_dual"), "accounting_limit", "policy_regime")
    out["regime_rank_eligible"] = ~term.eq("T_dual")

    # A compact, explicit status field.  `viable` is model-specific structural
    # viability (it includes each model's own structural/political gate).
    out["eval_status"] = np.select(
        [
            out["structural_viable"] & out["omega_pass"] & out["minC_floor_pass"],
            out["accounting_pass"] & ~out["structural_viable"],
        ],
        ["feasible_structural", "accounting_only"],
        default="infeasible",
    )
    return out


def main() -> None:
    zoo_path = RES / "Phase2_model_zoo_summary.csv"
    term_path = RES / "Phase2_terminal_comparison.csv"
    zoo = add_canonical_cols(pd.read_csv(zoo_path))
    term = add_canonical_cols(pd.read_csv(term_path))

    # Classify what T_dual numerically behaves like within the same model and
    # calibration.  This is diagnostic only; it does not alter a policy ranking.
    dual_class_rows = []
    for (agent, cal), g in term.groupby(["agent", "calibration"], dropna=False):
        duals = g[g["terminal"].astype(str).eq("T_dual")]
        if duals.empty:
            continue
        metrics = ["Omega_min", "minC_ratio", "A_end_over_GDP", "K_end_over_GDP",
                   "Y_end_index", "q_effective", "governance_cost"]
        for _, base in duals.iterrows():
            scen = base.get("scenario", "")
            # Match T_tax / T_equity in the same model, calibration and scenario.
            same_scen = g[g["scenario"].astype(str).eq(str(scen))]
            def dist(term_name: str) -> float:
                ref = same_scen[same_scen["terminal"].astype(str).eq(term_name)]
                if ref.empty:
                    # Buyout models use terminal-specific scenario names; if
                    # there is a unique same-terminal reference in this
                    # calibration, use it as the fallback.
                    alt = g[g["terminal"].astype(str).eq(term_name)]
                    if len(alt) == 1:
                        ref = alt
                if ref.empty:
                    return np.nan
                r = ref.iloc[0]
                vals = []
                for m in metrics:
                    if m in g.columns and pd.notna(base.get(m)) and pd.notna(r.get(m)):
                        denom = max(abs(float(r[m])), 1e-6)
                        vals.append(abs(float(base[m]) - float(r[m])) / denom)
                return float(np.mean(vals)) if vals else np.nan
            dt, de = dist("T_tax"), dist("T_equity")
            if not np.isfinite(dt) and not np.isfinite(de):
                cls = "unclassified"
            elif np.isfinite(dt) and (not np.isfinite(de) or dt <= de + 1e-6):
                cls = "tax_equivalent"
            elif np.isfinite(de) and (not np.isfinite(dt) or de < dt):
                cls = "equity_equivalent"
            else:
                cls = "other"
            dual_class_rows.append({
                "agent": agent, "calibration": cal,
                "dual_impl_class": cls,
                "dist_to_T_tax": dt, "dist_to_T_equity": de,
                "scenario": scen,
            })
    dclass = pd.DataFrame(dual_class_rows)
    term = term.merge(dclass, on=["agent", "calibration", "scenario"], how="left") if not dclass.empty else term
    zoo = zoo.merge(dclass[["agent", "calibration", "scenario", "dual_impl_class"]], on=["agent", "calibration", "scenario"], how="left") if not dclass.empty else zoo

    # Write full canonical zoo (keep all source columns) and a compact view.
    zoo.to_csv(OUT / "Phase2_model_zoo_canonical.csv", index=False)
    keep = ["agent", "model", "scenario", "calibration", "route", "terminal",
            "terminal_canonical", "regime_role", "regime_rank_eligible",
            "policy_order", "gA", "tau_K", "theta", "claim_eff",
            "equity_dividend_share_aftertax", "equity_base",
            "minC_raw", "minC_ratio", "minC_ratio_source", "minC_floor_pass",
            "Omega_min", "omega_pass", "A_end_over_GDP", "realization_gap",
            "A_realized_over_claim", "K_end_over_GDP", "Y_end_index",
            "debt_end_over_GDP", "debt_pass", "inflation_max",
            "governance_cost", "q_effective", "tax_base_over_GDP",
            "viable", "structural_viable", "phase2_success", "accounting_pass",
            "eval_status", "binding_gate", "dual_impl_class", "notes",
            "source_file"]
    keep = [c for c in keep if c in zoo.columns]
    zoo[keep].to_csv(OUT / "Phase2_model_zoo_canonical_compact.csv", index=False)

    # Terminal canonical table and a compact summary.
    term.to_csv(OUT / "Phase2_terminal_canonical_full.csv", index=False)
    term_keep = [c for c in keep if c in term.columns]
    # add terminal-only fields if dropped
    for c in ["scenario", "source_file", "notes"]:
        if c in term.columns and c not in term_keep:
            term_keep.append(c)
    term[term_keep].to_csv(OUT / "Phase2_terminal_canonical.csv", index=False)

    # Summary: one row per agent/calibration/terminal with median outcome.
    agg_cols = [c for c in ["Omega_min", "minC_ratio", "minC_floor_pass",
                            "A_end_over_GDP", "K_end_over_GDP", "Y_end_index",
                            "debt_end_over_GDP", "governance_cost", "q_effective",
                            "claim_eff"] if c in term.columns]
    term_sum = (term.groupby(["agent", "model", "calibration", "terminal", "terminal_canonical"], dropna=False)
                .agg(n=("terminal", "size"),
                     **{c: (c, "median") for c in agg_cols if c not in ["minC_floor_pass"]},
                     floor_pass_share=("minC_floor_pass", "mean"),
                     structural_viable_share=("structural_viable", "mean"),
                     accounting_pass_share=("accounting_pass", "mean"))
                .reset_index())
    term_sum.to_csv(OUT / "Phase2_terminal_canonical_summary.csv", index=False)

    # Dedicated T_dual audit table.
    dual_rows = term[term["terminal"].astype(str).eq("T_dual")].copy()
    dual_rows["compare_note"] = (
        "T_dual=tau=1 & theta=1 under after-tax equity: claim_eff=1, "
        "equity dividend=0. Diagnostic accounting limit only; not a separate regime."
    )
    dual_rows.to_csv(OUT / "Phase2_T_dual_audit.csv", index=False)

    # Machine-readable schema / notes.
    notes = f"""# P5 Phase 2 canonical evaluation layer

Generated by `scripts/build_canonical_evaluation.py`; it does not modify any
agent output or any Phase 1/P4/P3 file.

## Definitions

1. **Consumption floor ratio**: `minC_ratio = min_t C_t / C_floor`.
   `minC_ratio >= 1` passes. Raw `minC` is model-specific (some models report
   consumption/GDP, some report C/Cmin); it is preserved as `minC_raw` and must
   not be compared directly. Here `C_floor=0.30` (or each model's documented
   floor, exposed through `minC_ratio_source`).
2. **Effective public claim**:
   `claim_eff = 1 - (1 - tau_K)(1 - theta) = tau_K + theta(1-tau_K)`.
   This is the union of the tax claim and the public-equity claim; it is never
   additive beyond 1. Under the common after-tax equity convention, the equity
   dividend share is `theta*(1-tau_K)`, which is zero at `tau_K=1`.
3. **T_dual**: `tau_K=1, theta=1` is labeled `T_public_full` and flagged
   `regime_role=accounting_limit`. It is not a separate policy regime and is
   not included in regime rankings. `dual_impl_class` records whether the
   original model's T_dual numerically behaves like T_tax, T_equity, or neither
   within that model/calibration; it is a diagnostic of implementation
   inconsistency, not an economic finding.
4. **Status**:
   - `feasible_structural`: model's `viable=True`, Omega_min>=1 and
     minC_ratio>=1.
   - `accounting_only`: `phase2_success=True` but structural viable is false.
   - `infeasible`: otherwise.
   Caveat: `viable` itself differs by model and includes model-specific gates
   (capital flow, governance, politics); it is not a single cross-model judge.
   Use the **evaluation vector** (minC_ratio, Omega_min, A/GDP, K/Y, Y_end,
   debt, governance, binding_gate) before any scalar ranking.

## Files

- `Phase2_model_zoo_canonical.csv`: all 4,234 rows plus canonical columns.
- `Phase2_model_zoo_canonical_compact.csv`: key columns.
- `Phase2_terminal_canonical.csv`: 56 terminal-comparison rows, harmonized.
- `Phase2_terminal_canonical_summary.csv`: medians by agent/calibration/terminal.
- `Phase2_T_dual_audit.csv`: all T_dual rows with comparison note.
"""
    (OUT / "CANONICAL_EVALUATION.md").write_text(notes, encoding="utf-8")
    print("wrote", OUT)
    print("zoo", zoo.shape, "term", term.shape, "dual", dual_rows.shape)


if __name__ == "__main__":
    main()
"""Reviewer agreement in the generator pilot: weighted kappa and the share of ratings within one point."""
import pandas as pd
from statsmodels.stats.inter_rater import cohens_kappa
rp = pd.read_excel("outputs/2026-11-06-study-workbooks/Generator_Review_Pilot_WORKING.xlsx",
                   sheet_name="Review Packet")
for c in ["meaning", "answer", "naturalness", "script quality"]:
    a, b = rp[f"R1 {c} (1-5)"], rp[f"R2 {c} (1-5)"]
    t = pd.crosstab(a, b).reindex(index=range(1, 6), columns=range(1, 6), fill_value=0)
    k = cohens_kappa(t.values, wt="quadratic").kappa
    print(f"{c}: weighted kappa {k:.2f}, within 1 point {((a - b).abs() <= 1).mean():.0%}")

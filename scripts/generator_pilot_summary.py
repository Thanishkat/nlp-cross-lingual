"""Generator pilot: mean reviewer scores per generator, reviewer agreement, review-gate passes and the decision.

Reads the merged WORKING pilot workbook (both reviewers' ratings + the private Lead Key) and writes
results/table5_generator_pilot.csv. The decision follows the rule fixed before any score was seen (Lead Key V3):
meaning and answer decide (higher on both wins); a split, or a tie to one decimal place (rounded half up, as Excel
shows it), goes to mean naturalness. Criteria are never merged.

Usage (from the repository root): python scripts/generator_pilot_summary.py
"""
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd
from statsmodels.stats.inter_rater import cohens_kappa

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "outputs/2026-11-06-study-workbooks/Generator_Review_Pilot_WORKING.xlsx"
OUT = ROOT / "results/table5_generator_pilot.csv"
CRIT = {"meaning": "meaning", "answer": "answer", "naturalness": "naturalness", "script": "script quality"}


def r1(x):
    return Decimal(str(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


rp = pd.read_excel(WB, sheet_name="Review Packet")
lk = pd.read_excel(WB, sheet_name="Lead Key")[["Candidate ID", "Generator"]]
d = rp.merge(lk, on="Candidate ID", validate="one_to_one")
assert len(d) == 40 and d[[f"R{r} {c} (1-5)" for r in (1, 2) for c in CRIT.values()]].notna().all().all()

rows = []
for key, col in CRIT.items():
    a, b = d[f"R1 {col} (1-5)"], d[f"R2 {col} (1-5)"]
    t = pd.crosstab(a, b).reindex(index=range(1, 6), columns=range(1, 6), fill_value=0)
    d[key] = (a + b) / 2
    means = d.groupby("Generator")[key].mean()
    rows.append({"criterion": key, "gpt": means["GPT"], "claude": means["Claude"],
                 "weighted_kappa": cohens_kappa(t.values, wt="quadratic").kappa,
                 "within_one_point": ((a - b).abs() <= 1).mean()})
gate = ((d["R1 meaning (1-5)"] >= 4) & (d["R2 meaning (1-5)"] >= 4)
        & (d["R1 answer (1-5)"] >= 4) & (d["R2 answer (1-5)"] >= 4))
passes = gate.groupby(d["Generator"]).sum()
rows.append({"criterion": "passes_review_gate", "gpt": passes["GPT"], "claude": passes["Claude"],
             "weighted_kappa": None, "within_one_point": None})
res = pd.DataFrame(rows).set_index("criterion")

m, a = res.loc["meaning"], res.loc["answer"]
tie = r1(m.gpt) == r1(m.claude) or r1(a.gpt) == r1(a.claude)
if not tie and m.claude > m.gpt and a.claude > a.gpt:
    choice, step = "Claude", "1: higher on meaning and answer"
elif not tie and m.gpt > m.claude and a.gpt > a.claude:
    choice, step = "GPT", "1: higher on meaning and answer"
else:
    n = res.loc["naturalness"]
    choice = "Claude" if n.claude > n.gpt else "GPT" if n.gpt > n.claude else "tie"
    step = "2: split or tie on meaning/answer; naturalness decides"
res["decision"] = ""
res.loc["meaning", "decision"] = choice
res.loc["answer", "decision"] = f"rule step {step}"
OUT.parent.mkdir(exist_ok=True)
res.to_csv(OUT)
print(res.round(3).to_string())
print(f"\nchosen generator: {choice} (rule step {step}); n = 20 candidates per generator, 2 reviewers")

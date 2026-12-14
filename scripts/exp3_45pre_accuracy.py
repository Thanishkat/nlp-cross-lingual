"""Exp 3 accuracy on all 45 items before human review, kept apart from the reviewed 10-item pilot.

Reads exp3_raw_*.csv from a Kaggle download folder and writes results/table5_45pre_ABC.csv (correct answers per
version) and results/table7_45pre_codemixed_paired.csv (paired steps B-A, C-B, C-A per model: bootstrap 95% CI,
5,000 resamples, seed 42; exact McNemar; Holm over the 15 steps). Same method as analyze_experiments.py.

Run from the repository root:
    python scripts/exp3_45pre_accuracy.py results/kaggle_exp3_45pre_2026-12-12
"""
import glob
import os
import sys

import numpy as np
import pandas as pd
from statsmodels.stats.contingency_tables import mcnemar
from statsmodels.stats.multitest import multipletests

src = sys.argv[1] if len(sys.argv) > 1 else "results/kaggle_exp3_45pre_2026-12-12"
files = sorted(glob.glob(os.path.join(src, "exp3_raw_*.csv")))
if not files:
    sys.exit(f"No exp3_raw_*.csv in {src}")
raw = pd.concat(pd.read_csv(f) for f in files)
rng = np.random.default_rng(42)

t5 = raw.pivot_table(index="model", columns="condition", values="correct", aggfunc="sum")
t5["n_items"] = raw.groupby("model").item_id.nunique()
t5.to_csv("results/table5_45pre_ABC.csv")
print(t5)

rows = []
for m, g in raw.groupby("model"):
    w = g.pivot_table(index="item_id", columns="condition", values="correct")
    for step, (a, b) in {"B-A (Hindi in Roman letters)": ("A", "B"),
                         "C-B (Devanagari instead of Roman)": ("B", "C"),
                         "C-A (total)": ("A", "C")}.items():
        pair = w[[a, b]].dropna().astype(int)
        d = (pair[b] - pair[a]).to_numpy(dtype=float)
        boot = d[rng.integers(0, len(d), size=(5000, len(d)))].mean(axis=1)   # 5,000 bootstrap means
        tab = pd.crosstab(pair[a], pair[b]).reindex(index=[0, 1], columns=[0, 1], fill_value=0)
        rows.append(dict(model=m, step=step, n_items=len(d), delta=d.mean(),
                         ci_low=np.percentile(boot, 2.5), ci_high=np.percentile(boot, 97.5),
                         gained=int(((pair[a] == 0) & (pair[b] == 1)).sum()),
                         lost=int(((pair[a] == 1) & (pair[b] == 0)).sum()),
                         p_mcnemar=mcnemar(tab.values, exact=True).pvalue))
t7 = pd.DataFrame(rows)
t7["p_holm"] = multipletests(t7.p_mcnemar, method="holm")[1]
t7.round(4).to_csv("results/table7_45pre_codemixed_paired.csv", index=False)
print(t7.round(3).to_string())


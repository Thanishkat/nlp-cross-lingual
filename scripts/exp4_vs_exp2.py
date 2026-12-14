"""Exp 4 vs Exp 2: do the languages and scripts that line up worse with English also lose more accuracy?

Association only, not cause. The pooled Spearman over all model-language pairs is the test; the per-model
values have 6 points each and are exploratory. Also summarises where alignment peaks across the layers.
Run after analyze_experiments.py:  .venv\\Scripts\\python scripts\\exp4_vs_exp2.py
"""
import glob

import pandas as pd
from scipy.stats import spearmanr

R = "results/"
acc = pd.read_csv(R + "table2_accuracy.csv", index_col=0)
t6 = pd.read_csv(R + "table6_alignment.csv", index_col=0)          # best-layer top-1 retrieval
d = pd.DataFrame([dict(model=m, lang=l, best_layer_top1=t6.loc[m, l], accuracy=acc.loc[m, l],
                       drop_vs_english=acc.loc[m, l] - acc.loc[m, "eng_Latn"])
                  for m in t6.index for l in t6.columns])
d.round(3).to_csv(R + "table6b_alignment_vs_accuracy.csv", index=False)

r = spearmanr(d.best_layer_top1, d.drop_vs_english)
rows = [dict(scope="all models (test)", n=len(d), rho=r.statistic, p=r.pvalue)]
for m, g in d.groupby("model"):
    rr = spearmanr(g.best_layer_top1, g.drop_vs_english)
    rows.append(dict(scope=f"{m} (exploratory)", n=len(g), rho=rr.statistic, p=rr.pvalue))
sp = pd.DataFrame(rows)
sp.round(4).to_csv(R + "table6c_alignment_vs_accuracy_spearman.csv", index=False)

# Where does alignment peak? Mean top-1 by relative depth (0 = first layer, 1 = last layer)
r4 = pd.concat((pd.read_csv(f) for f in sorted(glob.glob(R + "exp4_raw_*.csv"))), ignore_index=True)
r4["depth"] = r4.layer / r4.model.map(r4.groupby("model").layer.max())
band = pd.cut(r4.depth, [-0.01, 0.0001, 0.3, 0.7, 0.9999, 1.0],
              labels=["first layer", "early", "middle (30-70%)", "late", "last layer"])
prof = r4.groupby([r4.model, band], observed=True).retrieval_top1.mean().unstack()
prof.loc["All models"] = r4.groupby(band, observed=True).retrieval_top1.mean()
prof.round(3).to_csv(R + "table6d_alignment_by_depth.csv")

print(sp.round(3).to_string(index=False))
print(prof.round(2).to_string())

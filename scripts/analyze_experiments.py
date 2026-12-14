"""Tables and figures for Experiments 1, 2 and 4 and the Exp 3 pilot. Run after copying the Kaggle CSVs into results/."""
import glob
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from scipy.stats import spearmanr
from statsmodels.stats.contingency_tables import mcnemar
from statsmodels.stats.multitest import multipletests

R = "results/"
rng = np.random.default_rng(42)
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
SEQ = LinearSegmentedColormap.from_list("seq", ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#666666", "text.color": "#191919", "axes.labelcolor": "#191919",
                     "xtick.color": "#666666", "ytick.color": "#666666", "axes.grid": True,
                     "grid.color": "#e6e6e6", "grid.linewidth": 0.8, "axes.axisbelow": True})

def heatmap(table, title, fname, vmin=None, vmax=None):
    fig, ax = plt.subplots(figsize=(1.5 + 0.8 * table.shape[1], 1.2 + 0.5 * table.shape[0]))
    im = ax.imshow(table.values, cmap=SEQ, vmin=vmin, vmax=vmax, aspect="auto")
    ax.grid(False)
    ax.set_xticks(range(table.shape[1]), table.columns, rotation=45, ha="right")
    ax.set_yticks(range(table.shape[0]), table.index)
    mid = (im.norm.vmin + im.norm.vmax) / 2
    for i in range(table.shape[0]):
        for j in range(table.shape[1]):
            v = table.values[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=8,
                        color="white" if v > mid else "#191919")
    fig.colorbar(im, ax=ax, shrink=0.8)
    ax.set_title(title, loc="left")
    fig.tight_layout(); fig.savefig(R + fname, dpi=200); plt.close(fig)

# Experiment 1: token tax
tax = pd.read_csv(R + "exp1_token_tax.csv")
t1 = tax.pivot(index="tokenizer", columns="lang", values="tax_vs_english")
t1 = t1[[c for c in tax.lang.unique() if c != "eng_Latn"]]
t1.round(2).to_csv(R + "table1_token_tax.csv")
heatmap(t1, "Token tax: tokens for the same content (English = 1)", "fig1_token_tax.png")

if glob.glob(R + "exp2_raw_*.csv"):   # skipped until the Kaggle Exp 2 files are in results/
    # Experiment 2: accuracy
    raw2 = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(R + "exp2_raw_*.csv")))
    acc = raw2.pivot_table(index="model", columns="lang", values="correct", aggfunc="mean")
    acc = acc[list(raw2.lang.unique())]
    acc.round(3).to_csv(R + "table2_accuracy.csv")
    heatmap(acc, "Belebele accuracy (chance = 0.25)", "fig2_accuracy.png", vmin=0.25, vmax=1)

    # Language step vs script step, paired on the same questions
    rng = np.random.default_rng(42)
    def paired(m, a, b):
        x = raw2[(raw2.model == m) & (raw2.lang == a)].set_index(["link", "qnum"]).correct
        y = raw2[(raw2.model == m) & (raw2.lang == b)].set_index(["link", "qnum"]).correct
        x, y = x.align(y, join="inner")
        d = (y - x).to_numpy(dtype=float)
        boot = d[rng.integers(0, len(d), size=(5000, len(d)))].mean(axis=1)   # 5,000 bootstrap means
        table = pd.crosstab(x, y).reindex(index=[0, 1], columns=[0, 1], fill_value=0)
        return len(d), d.mean(), *np.percentile(boot, [2.5, 97.5]), mcnemar(table.values, exact=True).pvalue

    NATIVE = {"hin": "hin_Deva", "ben": "ben_Beng", "urd": "urd_Arab", "npi": "npi_Deva"}
    STEPS = ["language (English to Romanized)", "script (Romanized to native)"]
    rows = []
    for m in sorted(raw2.model.unique()):
        have = set(raw2[raw2.model == m].lang)
        for fam, native in NATIVE.items():
            for step, (a, b) in zip(STEPS, [("eng_Latn", fam + "_Latn"), (fam + "_Latn", native)]):
                if {a, b} <= have:
                    n, d, lo, hi, p = paired(m, a, b)
                    rows.append(dict(model=m, language=fam, step=step, n_paired=n, delta=d,
                                     ci_low=lo, ci_high=hi, p_mcnemar=p))
    dec = pd.DataFrame(rows)
    dec["p_holm"] = multipletests(dec.p_mcnemar, method="holm")[1]
    dec.round(4).to_csv(R + "table3_language_vs_script.csv", index=False)
    print(dec.round(3).to_string())

    models, fams = sorted(dec.model.unique()), [f for f in NATIVE if f in set(dec.language)]
    fig, axes = plt.subplots(1, len(fams), figsize=(3.3 * len(fams), 1.0 + 0.55 * len(models)),
                             sharey=True, sharex=True)
    axes = np.atleast_1d(axes)
    for ax, fam in zip(axes, fams):
        for k, (step, color) in enumerate(zip(STEPS, [BLUE, ORANGE])):
            s = dec[(dec.language == fam) & (dec.step == step)].set_index("model").reindex(models)
            y = np.arange(len(models)) + (k - 0.5) * 0.38
            ax.barh(y, s.delta, height=0.34, color=color, label=step if fam == fams[0] else None)
            ax.errorbar(s.delta, y, xerr=[s.delta - s.ci_low, s.ci_high - s.delta], fmt="none",
                        ecolor="#191919", elinewidth=1, capsize=2)
        ax.axvline(0, color="#666666", lw=0.8)
        ax.set_title(fam, loc="left"); ax.set_xlabel("accuracy change")
    axes[0].set_yticks(range(len(models)), models)
    fig.legend(loc="upper center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.9)); fig.savefig(R + "fig3_language_vs_script.png", dpi=200)
    plt.close(fig)

    # Token tax vs accuracy drop (association, not cause)
    long = acc.stack().rename("accuracy").reset_index()
    long["drop_vs_english"] = long.accuracy - long.model.map(acc["eng_Latn"])
    merged = long.merge(tax.rename(columns={"tokenizer": "model"}), on=["model", "lang"])
    merged = merged[merged.lang != "eng_Latn"].copy()
    rho, p = spearmanr(merged.tax_vs_english, merged.drop_vs_english)
    print(f"Token tax vs accuracy change: Spearman rho = {rho:.2f}, p = {p:.3g}, n = {len(merged)}")
    merged.to_csv(R + "table4_tax_vs_accuracy.csv", index=False)
    merged["script"] = np.where(merged.lang.str.endswith("_Latn"), "Romanized", "Native script")
    fig, ax = plt.subplots(figsize=(5.5, 4))
    for lab, color in [("Romanized", BLUE), ("Native script", ORANGE)]:
        g = merged[merged.script == lab]
        ax.scatter(g.tax_vs_english, g.drop_vs_english, s=40, color=color, label=lab,
                   edgecolor="white", linewidth=1)
    ax.axhline(0, color="#666666", lw=0.8)
    ax.set_xlabel("token tax (English = 1)"); ax.set_ylabel("accuracy change vs English")
    ax.set_title(f"Token tax vs accuracy (Spearman rho = {rho:.2f})", loc="left")
    ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(R + "fig4_tax_vs_accuracy.png", dpi=200); plt.close(fig)

# Experiment 3: code-mixed pilot (A/B/C)
if glob.glob(R + "exp3_raw_*.csv"):
    raw3 = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(R + "exp3_raw_*.csv")))
    t5 = raw3.pivot_table(index="model", columns="condition", values="correct", aggfunc="sum")
    t5.to_csv(R + "table5_pilot_ABC.csv")
    print(f"Pilot: correct out of {raw3.item_id.nunique()} items\n", t5)
    rows3 = []
    for m, g in raw3.groupby("model"):   # paired by item: B-A, C-B, C-A
        w = g.pivot_table(index="item_id", columns="condition", values="correct")
        for step, (a, b) in {"B-A (Hindi in Roman letters)": ("A", "B"),
                             "C-B (Devanagari instead of Roman)": ("B", "C"),
                             "C-A (total)": ("A", "C")}.items():
            pair = w[[a, b]].dropna().astype(int)
            d = (pair[b] - pair[a]).to_numpy(dtype=float)
            boot = d[rng.integers(0, len(d), size=(5000, len(d)))].mean(axis=1)   # 5,000 bootstrap means
            tab = pd.crosstab(pair[a], pair[b]).reindex(index=[0, 1], columns=[0, 1], fill_value=0)
            rows3.append(dict(model=m, step=step, n_items=len(d), delta=d.mean(),
                              ci_low=np.percentile(boot, 2.5), ci_high=np.percentile(boot, 97.5),
                              p_mcnemar=mcnemar(tab.values, exact=True).pvalue))
    t7 = pd.DataFrame(rows3)
    t7["p_holm"] = multipletests(t7.p_mcnemar, method="holm")[1]
    t7.round(4).to_csv(R + "table7_codemixed_paired.csv", index=False)
    print(t7.round(3).to_string())

# Experiment 4: alignment with English, layer by layer
if glob.glob(R + "exp4_raw_*.csv"):
    raw4 = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(R + "exp4_raw_*.csv")))
    m4 = sorted(raw4.model.unique())
    fig, axes = plt.subplots(1, len(m4), figsize=(3.8 * len(m4), 3.4), sharey=True)
    axes = np.atleast_1d(axes)
    FAM = {"hin": BLUE, "ben": ORANGE, "urd": AQUA}
    for ax, m in zip(axes, m4):
        for lang, g in raw4[raw4.model == m].groupby("lang"):
            ax.plot(g.layer, g.retrieval_top1, lw=2, color=FAM[lang[:3]],
                    ls="--" if lang.endswith("_Latn") else "-", label=lang)
        ax.set_title(m, loc="left"); ax.set_xlabel("layer")
    axes[0].set_ylabel("finds its English twin (top-1)")
    axes[-1].legend(frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(R + "fig5_alignment_by_layer.png", dpi=200); plt.close(fig)
    raw4.groupby(["model", "lang"]).retrieval_top1.max().unstack().round(2).to_csv(R + "table6_alignment.csv")
print("Done: tables and figures are in results/")

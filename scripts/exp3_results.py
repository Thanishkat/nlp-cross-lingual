"""Experiment 3 results, laid out like Tokenizer_Accuracy_Feasibility_Template.xlsx, plus the statistics.

Usage: python scripts/exp3_results.py [stimuli.csv] [tokenizer file pattern] [folder with exp3_raw_*.csv]

Reads   data/private/stimuli_45/stimuli.csv the prompts (reviewed set; default)
        results/exp3_45_tok_*.csv           tokenizer metrics, one file per model (laptop)
        results/exp3_raw_*.csv              accuracy, one file per model (Kaggle)
Writes  results/Exp3_Results.xlsx           sheets: Runs, Summary, Paired Deltas, Item CMI QC,
                                            Paired Stats, Regression, Case Studies
        results/table8_summary.csv, table8b_paired_stats.csv, table9_regression.csv, table10_cases.csv
Exp3_Results.xlsx and table10_cases.csv contain item text and are kept out of Git.
The reported pilot table (table7_codemixed_paired.csv, from analyze_experiments.py) is never overwritten.

For the 10-item pilot, or the 45 items before review:
  python scripts/exp3_results.py data/private/stimuli.csv "results/exp3_tok_*.csv"
  python scripts/exp3_results.py data/private/stimuli_45_prereview/stimuli.csv "results/exp3_45pre_tok_*.csv" results/kaggle_exp3_45pre_2026-12-12
"""
import glob
import re
import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.stats.contingency_tables import mcnemar
from statsmodels.stats.multitest import multipletests

sys.stdout.reconfigure(encoding="utf-8")
R = "results/"
STIM = sys.argv[1] if len(sys.argv) > 1 else "data/private/stimuli_45/stimuli.csv"
TOK_FILES = sys.argv[2] if len(sys.argv) > 2 else R + "exp3_45_tok_*.csv"
RAW_DIR = sys.argv[3] if len(sys.argv) > 3 else R
# tokenizer file suffix -> the model name the Kaggle notebook uses, and back to the Hugging Face repo
NAME = {"Qwen3-8B": "Qwen3-8B", "Llama-3.1-8B-Instruct": "Llama-3.1-8B", "sarvam-1": "Sarvam-1",
        "gemma-3-4b-it": "Gemma-3-4B", "Mistral-7B-Instruct-v0.3": "Mistral-7B-v0.3"}
REPO = {"Qwen3-8B": "Qwen/Qwen3-8B", "Llama-3.1-8B": "unsloth/Llama-3.1-8B-Instruct",
        "Sarvam-1": "sarvamai/sarvam-1", "Gemma-3-4B": "unsloth/gemma-3-4b-it",
        "Mistral-7B-v0.3": "mistralai/Mistral-7B-Instruct-v0.3"}
FIELD_RE = {"Belebele": r"Passage: (.*?)\nQuestion: (.*?)\nA\. ",
            "XNLI": r"Premise: (.*?)\nHypothesis: (.*)$",
            "MMMLU": r"Question: (.*?)\nA\. "}
STRIP = ".,;:!?\"'()[]{}“”‘’-–—।"
KEYS = ["model", "item_id", "condition"]
TOK_COLS = ["plain_prompt_token_count", "chat_input_token_count", "chat_template_status",
            "lexical_token_count", "hindi_span_count", "hindi_span_token_count", "hindi_span_word_count",
            "hindi_token_fertility", "hindi_single_token_retention", "hindi_chars_per_token"]
STEPS = {"B-A (Hindi in Roman letters)": ("A", "B"),
         "C-B (Devanagari instead of Roman)": ("B", "C"),
         "C-A (total)": ("A", "C")}


def words(text):
    """CMI word count, the same rule as the Human Review sheet and new_items.py."""
    n = 0
    for w in str(text or "").split():
        w = w.strip(STRIP)
        if w and not any(ch.isdigit() for ch in w):
            n += 1
    return n


def parts(cell):
    return [s.strip() for s in str(cell or "").split("|") if s.strip()]


def load(pattern, model_from_file=False):
    frames = []
    for f in sorted(glob.glob(pattern)):
        df = pd.read_csv(f, dtype={"item_id": str, "condition": str})
        if model_from_file:
            key = re.search(r"tok_(.+)\.csv$", f.replace("\\", "/")).group(1)
            df["model"] = NAME.get(key, key)
        frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


st = pd.read_csv(STIM, encoding="utf-8-sig", dtype=str, keep_default_na=False)
raw = load(RAW_DIR.rstrip("/\\") + "/exp3_raw_*.csv")
tok = load(TOK_FILES, model_from_file=True)
if raw.empty and tok.empty:
    sys.exit(f"No exp3_raw_*.csv in {RAW_DIR} and no files matching {TOK_FILES}.")
models = sorted(set(raw.get("model", [])) | set(tok.get("model", [])))
print(f"{st.item_id.nunique()} items, {len(st)} prompts, models: {', '.join(models)}")

# ---- Runs: one row per prompt x model, as in the template's Runs sheet
runs = st.merge(pd.DataFrame({"model": models}), how="cross")
if not raw.empty:
    runs = runs.merge(raw[KEYS + ["pred", "correct", "n_input_tokens"]], on=KEYS, how="left")
if not tok.empty:
    runs = runs.merge(tok[KEYS + [c for c in TOK_COLS if c in tok.columns]], on=KEYS, how="left")
for c in ["pred", "correct", "n_input_tokens"] + TOK_COLS:
    if c not in runs.columns:
        runs[c] = np.nan
for c in ["correct", "n_input_tokens"] + [c for c in TOK_COLS if c != "chat_template_status"]:
    runs[c] = pd.to_numeric(runs[c], errors="coerce")
runs["input_tokens"] = runs["chat_input_token_count"].fillna(runs["plain_prompt_token_count"])
a_tok = runs[runs.condition == "A"].drop_duplicates(["model", "item_id"]).set_index(["model", "item_id"])["input_tokens"]
runs["matched_A_tokens"] = [a_tok.get((m, i), np.nan) for m, i in zip(runs.model, runs.item_id)]
runs["token_inflation_vs_A"] = (runs.input_tokens - runs.matched_A_tokens) / runs.matched_A_tokens
runs_out = runs.rename(columns={
    "prompt_id": "Prompt ID", "item_id": "Item ID", "dataset": "Benchmark", "condition": "Condition",
    "gold_answer": "Gold answer", "prompt_text": "Prompt text", "romanized_hindi_spans": "Romanized Hindi spans",
    "devanagari_hindi_spans": "Devanagari Hindi spans", "model": "Model",
    "plain_prompt_token_count": "Plain prompt tokens", "chat_input_token_count": "Actual chat input tokens",
    "chat_template_status": "Chat-template status", "lexical_token_count": "Lexical prompt tokens",
    "hindi_span_count": "Hindi span count", "hindi_span_token_count": "Hindi span tokens",
    "hindi_span_word_count": "Hindi word count", "hindi_token_fertility": "Hindi token fertility",
    "hindi_single_token_retention": "Hindi single-token retention",
    "hindi_chars_per_token": "Hindi span chars per token", "matched_A_tokens": "Matched A input tokens",
    "token_inflation_vs_A": "Token inflation vs A", "n_input_tokens": "Model input tokens (Kaggle run)",
    "pred": "Parsed answer", "correct": "Correct (1/0)"}).drop(columns=["input_tokens"])

# ---- Summary: model x benchmark x condition, plus "All" benchmarks
def summarise(df, by):
    return df.groupby(by).agg(**{
        "Attempted outputs": ("correct", "count"), "Accuracy": ("correct", "mean"),
        "Mean Hindi fertility": ("hindi_token_fertility", "mean"),
        "Mean single-token retention": ("hindi_single_token_retention", "mean"),
        "Mean characters/token": ("hindi_chars_per_token", "mean"),
        "Mean token inflation vs A": ("token_inflation_vs_A", "mean")}).reset_index()

overall = summarise(runs, ["model", "condition"])
overall.insert(1, "dataset", "All")
summary = pd.concat([overall, summarise(runs, ["model", "dataset", "condition"])], ignore_index=True)
summary = summary.rename(columns={"model": "Model", "dataset": "Benchmark", "condition": "Condition"})
summary.round(4).to_csv(R + "table8_summary.csv", index=False)

# ---- Paired Deltas: per model and item
scored = runs.dropna(subset=["correct"])
if scored.empty:
    deltas = pd.DataFrame(columns=["model", "item_id", "dataset", "A", "B", "C"])
else:
    deltas = scored.pivot_table(index=["model", "item_id", "dataset"], columns="condition",
                                values="correct").reset_index()
    deltas.columns.name = None
for c in "ABC":
    if c not in deltas.columns:
        deltas[c] = np.nan
deltas["B - A"], deltas["C - B"], deltas["C - A"] = deltas.B - deltas.A, deltas.C - deltas.B, deltas.C - deltas.A

# ---- Paired Stats: the same bootstrap + exact McNemar + Holm as Experiment 2
rng = np.random.default_rng(42)
rows = []
for m, g in deltas.groupby("model"):
    for step, (a, b) in STEPS.items():
        pair = g[[a, b]].dropna().astype(int)
        if pair.empty:
            continue
        d = (pair[b] - pair[a]).to_numpy(dtype=float)
        boot = d[rng.integers(0, len(d), size=(5000, len(d)))].mean(axis=1)   # 5,000 bootstrap means
        tab = pd.crosstab(pair[a], pair[b]).reindex(index=[0, 1], columns=[0, 1], fill_value=0)
        rows.append(dict(model=m, step=step, n_items=len(d), acc_before=pair[a].mean(), acc_after=pair[b].mean(),
                         delta=d.mean(), ci_low=np.percentile(boot, 2.5), ci_high=np.percentile(boot, 97.5),
                         p_mcnemar=mcnemar(tab.values, exact=True).pvalue))
stats = pd.DataFrame(rows)
if not stats.empty:
    stats["p_holm"] = multipletests(stats.p_mcnemar, method="holm")[1]
    stats.round(4).to_csv(R + "table8b_paired_stats.csv", index=False)
    print("\nPaired accuracy changes (95% CI, McNemar p after Holm):")
    print(stats[["model", "step", "n_items", "delta", "ci_low", "ci_high", "p_holm"]].round(3).to_string(index=False))

# ---- Regression: does extra fragmentation predict errors beyond the condition itself?
# Logistic GEE, clustered by item: correct ~ condition + token inflation (+ model)
reg = pd.DataFrame()
d = runs.dropna(subset=["correct", "token_inflation_vs_A"]).copy()
if len(d) and d.condition.nunique() == 3 and d.token_inflation_vs_A.std() > 0:
    d["inflation_z"] = (d.token_inflation_vs_A - d.token_inflation_vs_A.mean()) / d.token_inflation_vs_A.std()
    formula = "correct ~ C(condition, Treatment('A')) + inflation_z" + (" + C(model)" if d.model.nunique() > 1 else "")
    try:
        res = smf.gee(formula, groups="item_id", data=d, family=sm.families.Binomial()).fit()
        ci = res.conf_int()
        reg = pd.DataFrame({"term": res.params.index, "coef": res.params.values,
                            "odds_ratio": np.exp(res.params.values), "or_ci_low": np.exp(ci[0].values),
                            "or_ci_high": np.exp(ci[1].values), "p": res.pvalues.values})
        reg.round(4).to_csv(R + "table9_regression.csv", index=False)
        print("\nLogistic GEE (odds ratios; inflation_z = 1 SD more tokens than the English version):")
        print(reg[["term", "odds_ratio", "or_ci_low", "or_ci_high", "p"]].round(3).to_string(index=False))
    except Exception as e:
        print("Regression skipped:", repr(e))

# ---- Item CMI QC: recomputed from the final prompts
qc = []
for item, g in st.groupby("item_id"):
    rec = {"Item ID": item, "Benchmark": g.dataset.iloc[0]}
    for cond, col in (("B", "romanized_hindi_spans"), ("C", "devanagari_hindi_spans")):
        row = g[g.condition == cond]
        if row.empty:
            continue
        r = row.iloc[0]
        m = re.search(FIELD_RE.get(r.dataset, r"$^"), r.prompt_text.replace("\r\n", "\n"), re.S)
        hi = sum(words(s) for s in parts(r[col]))
        en = sum(words(x) for x in m.groups()) - hi if m else np.nan
        rec[f"English words ({cond})"], rec[f"Hindi words ({cond})"] = en, hi
        rec[f"CMI ({cond})"] = round(1 - max(en, hi) / (en + hi), 4) if m and en + hi else np.nan
    rec["CMI gate"] = "PASS" if all(0.28 <= rec.get(f"CMI ({c})", -1) <= 0.32 for c in "BC") else "CHECK"
    qc.append(rec)
qc = pd.DataFrame(qc)

# ---- Case Studies: right in English (A), wrong once Hindi is in (B or C)
cases = deltas[(deltas.A == 1) & ((deltas.B == 0) | (deltas.C == 0))].copy()
fert = runs.drop_duplicates(KEYS).set_index(KEYS)["hindi_token_fertility"]
ro = st[st.condition == "B"].set_index("item_id")["romanized_hindi_spans"]
de = st[st.condition == "C"].set_index("item_id")["devanagari_hindi_spans"]
cases["B fertility"] = [fert.get((m, i, "B"), np.nan) for m, i in zip(cases.model, cases.item_id)]
cases["C fertility"] = [fert.get((m, i, "C"), np.nan) for m, i in zip(cases.model, cases.item_id)]
cases["Romanized spans"] = cases.item_id.map(ro)
cases["Devanagari spans"] = cases.item_id.map(de)
try:
    from transformers import AutoTokenizer
    cache = {}

    def pieces(model, spans):
        if model not in cache:
            cache[model] = AutoTokenizer.from_pretrained(REPO.get(model, model))
        t = cache[model]
        return " | ".join("·".join(t.decode([i]) for i in t.encode(s, add_special_tokens=False))
                          for s in parts(spans))

    cases["Romanized token pieces"] = [pieces(m, s) for m, s in zip(cases.model, cases["Romanized spans"])]
    cases["Devanagari token pieces"] = [pieces(m, s) for m, s in zip(cases.model, cases["Devanagari spans"])]
except Exception as e:
    print("Token pieces skipped:", repr(e))
cases.to_csv(R + "table10_cases.csv", index=False, encoding="utf-8-sig")

with pd.ExcelWriter(R + "Exp3_Results.xlsx") as xw:
    runs_out.to_excel(xw, sheet_name="Runs", index=False)
    summary.round(4).to_excel(xw, sheet_name="Summary", index=False)
    deltas.to_excel(xw, sheet_name="Paired Deltas", index=False)
    qc.to_excel(xw, sheet_name="Item CMI QC", index=False)
    stats.round(4).to_excel(xw, sheet_name="Paired Stats", index=False)
    reg.round(4).to_excel(xw, sheet_name="Regression", index=False)
    cases.to_excel(xw, sheet_name="Case Studies", index=False)
print(f"\nWrote {R}Exp3_Results.xlsx: {len(runs_out)} runs, {len(cases)} case-study rows, "
      f"{(qc['CMI gate'] == 'PASS').sum() if len(qc) else 0}/{len(qc)} items pass the CMI gate")

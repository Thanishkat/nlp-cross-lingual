"""Exp 3 token cost on all 45 items before human review.

Reads the per-prompt token counts that measure_tokenizers.py wrote for the 45 items (results/exp3_45pre_tok_*.csv,
one file per tokenizer, kept out of Git because they contain prompt text) and writes
results/table7b_45pre_tokens.csv: for each model, the prompt length with the chat template of B and C relative to A
(mean of per-item ratios, bootstrap 95% CI over items, 10,000 resamples, seed 42), the Hindi tokens per Hindi word
in B and C, and the number of items whose Devanagari version needs more tokens than the Romanized one.

It reproduces the table used in the final report and slides exactly.

Run from the repository root:
    python scripts/exp3_45pre_tokens.py
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

NAMES = {"Qwen3-8B": "Qwen3-8B", "Llama-3.1-8B-Instruct": "Llama-3.1-8B", "gemma-3-4b-it": "Gemma-3-4B",
         "Mistral-7B-Instruct-v0.3": "Mistral-7B-v0.3", "sarvam-1": "Sarvam-1"}
PREFIX = "exp3_45pre_tok_"

files = sorted(glob.glob(os.path.join("results", PREFIX + "*.csv")))
if not files:
    sys.exit("No results/exp3_45pre_tok_*.csv found; run measure_tokenizers.py on the 45 items first.")
rng = np.random.default_rng(42)
rows = []
for f in files:
    model = NAMES[os.path.basename(f)[len(PREFIX):-len(".csv")]]
    d = pd.read_csv(f)
    tokens = d.pivot(index="item_id", columns="condition", values="chat_input_token_count")
    span_tokens = d.pivot(index="item_id", columns="condition", values="hindi_span_token_count")
    span_words = d.pivot(index="item_id", columns="condition", values="hindi_span_word_count")
    row = {"model": model, "n_items": len(tokens)}
    for name, (num, den) in {"B_vs_A": ("B", "A"), "C_vs_A": ("C", "A"), "C_vs_B": ("C", "B")}.items():
        ratio = (tokens[num] / tokens[den]).to_numpy(dtype=float)
        boot = ratio[rng.integers(0, len(ratio), size=(10000, len(ratio)))].mean(axis=1)
        row[name + "_ratio"] = ratio.mean()
        row[name + "_ci_low"], row[name + "_ci_high"] = np.percentile(boot, [2.5, 97.5])
    for v in "BC":
        row["hindi_tokens_per_word_" + v] = span_tokens[v].sum() / span_words[v].sum()
    row["C_more_tokens_than_B_items"] = int((tokens["C"] > tokens["B"]).sum())
    rows.append(row)

table = pd.DataFrame(rows).sort_values("model")
table.round(4).to_csv(os.path.join("results", "table7b_45pre_tokens.csv"), index=False)
print(table.round(3).to_string(index=False))

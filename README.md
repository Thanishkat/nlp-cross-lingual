# English-Hindi Code-Switching and Tokenizer Fragmentation in Large Language Models

This repository holds the code for a study of how language mixing and script affect large language models on Hindi-English input. There are four experiments. **Experiment 1** measures the "token tax": how many more tokens each tokenizer needs for the same Belebele text in Indian languages and scripts than in English. **Experiment 2** measures Belebele accuracy in English and in Romanized versus native-script versions of the same questions. **Experiment 3** tests 45 matched items from Belebele, XNLI and MMMLU in three conditions: A (English), B (English with about 30% Hindi in Roman letters) and C (the same Hindi in Devanagari). It relates accuracy to tokenizer fragmentation. **Experiment 4** measures, layer by layer, how closely each model's hidden states for a non-English sentence match its English version. Five open models are used: Qwen3-8B, Llama-3.1-8B-Instruct, Gemma-3-4B-it, Mistral-7B-Instruct-v0.3 and Sarvam-1. Links between tokenization and accuracy are associations, not causal effects.

## Repository layout

```
configs/models.yaml      Original candidate model list (not read by any script)
data/prompts/            Early seed prompts in five language forms (not used by the experiments)
data/dataset_manifest_template.csv   Column schema for a planned larger dataset
docs/                    Protocols, research design and literature notes
experiments/             Condition matrix and run-log templates
notebooks/kaggle_notebook.ipynb   Kaggle GPU notebook for Experiments 2, 3 (accuracy) and 4
research_library/        Reading list, paper table and BibTeX
scripts/                 Command-line scripts (see "Running the experiments")
src/crosslingual/        Python package: tokenizer metrics, answer scoring, local inference, CSV I/O
tests/                   Unit tests (no downloads needed)

Not in Git (see "Privacy"):
data/private/            Benchmark-derived items, workbooks and stimulus CSVs
outputs/                 Study workbooks (generator review pilot)
results/                 Raw model outputs, tables and figures
```

Useful starting points in `docs/`: `experiment_protocol_v1.md` (A/B/C design, CMI gate, review gate), `research_design.md` (research questions) and `indic_papers_synthesis.md` (background).

## Setup

You need Python 3.10 or newer.

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e .
```

Linux or macOS:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

`pip install -e .` installs the `crosslingual` package and every dependency the scripts use (transformers, torch, accelerate, huggingface-hub, datasets, tiktoken, pandas, numpy, scipy, statsmodels, matplotlib, openpyxl, PyYAML, python-dotenv). The optional extra `.[dev]` adds ruff and pytest.

Versions in the local study environment (the Kaggle environment may differ): Python 3.11.2, transformers 5.24.1, torch 2.15.0, datasets 5.2.0, tiktoken 0.14.0, statsmodels 0.15.0, matplotlib 3.11.2, pandas 3.1.2.

**Hugging Face token.** The scripts read `HF_TOKEN` from the environment. They do not load a `.env` file. `.env.example` lists the variable names. Gated models also need their terms accepted on the Hugging Face website.

```powershell
$env:HF_TOKEN = "<your token>"   # PowerShell
```

```bash
export HF_TOKEN="<your token>"   # bash
```

**Working folder.** Run every command from the repository root. The scripts use relative paths such as `results/` and `data/private/`. Create the results folder once, because several scripts do not create it:

```
mkdir results
```

## Data

### Public datasets (Hugging Face)

The scripts download these with `datasets.load_dataset`, always the `test` split.

| Dataset | Configurations | Used for |
|---|---|---|
| `facebook/belebele` | 16 configurations: `eng_Latn`, `hin_Latn`, `hin_Deva`, `mar_Deva`, `npi_Latn`, `npi_Deva`, `ben_Latn`, `ben_Beng`, `urd_Latn`, `urd_Arab`, `guj_Gujr`, `pan_Guru`, `tel_Telu`, `tam_Taml`, `kan_Knda`, `mal_Mlym` | Exp 1; Exp 2 (Kaggle); Exp 3 items (`eng_Latn`, `hin_Deva`, `hin_Latn`) |
| `facebook/xnli` | `en`, `hi` | Exp 3 items |
| `cais/mmlu` | `all` | Exp 3 items (English) |
| `openai/MMMLU` | `HI_IN` | Exp 3 items (Hindi) |

No dataset revision is pinned. Check each dataset card for its licence before you share any text derived from it.

### Private items (not in the repository)

The 45 Experiment 3 items are 10 pilot items plus 35 new items (NEW-011 to NEW-045). Their text comes from the benchmarks above, so it is kept in `data/private/` and `outputs/`, which Git ignores. The code expects these files:

| Path | Contents | Made by |
|---|---|---|
| `data/private/Hinglish_Tokenizer_Evaluation.xlsx` | Master tracker with the 10 pilot items (sheets Prompt Tracker, Human Review) | by hand |
| `data/private/stimuli.csv` | The 10 pilot items as A/B/C prompts | `export_workbook_prompts.py` |
| `outputs/2026-11-06-study-workbooks/Generator_Review_Pilot.xlsx` | Generator brief (sheet Generation Prompt, cell B3) and rating scales (sheet Instructions) | by hand |
| `outputs/2026-11-06-study-workbooks/Generator_Review_Pilot_WORKING.xlsx` | Generator pilot: both reviewers' ratings (Review Packet) and the blinding key (Lead Key) | by hand |
| `data/private/new_items_35.xlsx` | The 35 new items with spans and B/C prompts (sheets Items, Replacement log) | `new_items.py source`, then by hand |
| `data/private/briefs/*.txt` | Generation briefs, one per item | `new_items.py briefs` |
| `data/private/Review_35_R1_b<n>.xlsx`, `..._R2_b<n>.xlsx` | Reviewer files, one pair per batch | `new_items.py review` |
| `data/private/Review_35_merged.xlsx` | Both reviewers' scores for the new items | `new_items.py merge` |
| `data/private/stimuli_45/stimuli.csv` | Final reviewed set: 45 items as A/B/C prompts | `new_items.py merge` |
| `data/private/stimuli_45_prereview/stimuli.csv` | Preliminary set before human review | `new_items.py prereview` |

### Rebuilding the private items

1. Export the 10 pilot items from the master tracker. The export stops if any filled-in item is not yet marked Include or Exclude after review, or fails the CMI gate.

   ```
   python scripts/export_workbook_prompts.py --workbook data/private/Hinglish_Tokenizer_Evaluation.xlsx --output data/private/stimuli.csv
   ```

2. Build the 35 new items, one step at a time:

   ```
   python scripts/new_items.py source      # seed-42 draw: 11 Belebele, 12 XNLI, 12 MMMLU -> data/private/new_items_35.xlsx
   python scripts/new_items.py check       # CMI, span and word-order checks on the filled rows
   python scripts/new_items.py briefs      # generation briefs -> data/private/briefs/ (add --pilot for the 10 pilot items)
   python scripts/new_items.py review      # next batch of reviewer files for two reviewers
   python scripts/new_items.py merge       # inclusion rule -> data/private/stimuli_45/stimuli.csv
   python scripts/new_items.py prereview   # optional, preliminary: all checked items before review
   ```

   `source` downloads the four datasets. It skips items already in the master tracker, so it needs that workbook. It will not overwrite an existing `new_items_35.xlsx`. Between `check` and `review`, the chosen generator writes the B and C prompts from each brief, and these are pasted into `new_items_35.xlsx`. Run `check` again until every item is "ready for review".

3. Replace unusable items by continuing the same seed-42 draw (rules in the script's docstring):

   ```
   python scripts/replace_broken_items.py candidates
   python scripts/replace_broken_items.py apply X M1 M2
   python scripts/replace_broken_items.py replace-later NEW-024 E
   ```

   This script downloads the datasets and reads the private workbooks before it checks its arguments. Even a run without arguments needs network access and the private files.

### Generator and review rules

The code enforces or records these rules:

- English stays the matrix language. The Hindi spans follow the official Hindi translation of the same item (Belebele `hin_Deva`/`hin_Latn`, XNLI `hi`, MMMLU `HI_IN`).
- **CMI gate**, per item, for B and for C: CMI = 1 − max(EN, HI) / (EN + HI) must be between 0.28 and 0.32. Words are counted only in the switchable fields: Belebele passage and question, XNLI premise and hypothesis, MMMLU question. Edge punctuation is stripped and words containing digits are dropped. Every word inside a Hindi span counts as Hindi.
- B and C use the same spans in the same order. C is the Devanagari form of B's Romanized spans, with the same word counts.
- Everything outside the switchable fields (instructions, labels, answer options) must be identical to A.
- Each span must appear word for word in its prompt, because the tokenizer metrics find spans by exact match.
- Word order: Hindi is verb-final, so English words that belong to a Hindi verb must not follow it. `check` warns about this but does not block.
- **Generator choice** (GPT or Claude) follows a rule fixed before scoring, in `generator_pilot_summary.py`. The generator with higher mean scores on both meaning and answer wins. A split or a tie (to one decimal place) goes to naturalness.
- **Inclusion**: two reviewers rate each B and C prompt from 1 to 5 on meaning, answer, naturalness and script quality. `merge` includes an item only if every meaning and answer score is 4 or higher.
- **Replacement**: an item is replaced only if the benchmark item is broken, or if it cannot reach the CMI gate while English stays the matrix language. The replacement is the next pick in the continued seed-42 draw.

The full generator brief is the text in Generation Prompt, cell B3, of the private pilot workbook. It is not in this repository.

## Running the experiments

Run the steps in this order. "Kaggle" means the GPU notebook described below.

| Step | Command | Hardware | Writes to `results/` |
|---|---|---|---|
| Exp 1 | `python scripts/exp1_token_tax.py` | CPU, internet | `exp1_token_tax.csv`, `exp1b_vocab_coverage.csv` |
| Exp 2 | Kaggle notebook | GPU | `exp2_raw_*.csv` |
| Exp 3 tokenizer metrics | `python scripts/measure_tokenizers.py ...` (one run per model, below) | CPU, internet | `exp3_45_tok_<model>.csv` |
| Exp 3 accuracy | Kaggle notebook | GPU | `exp3_raw_*.csv` |
| Exp 4 | Kaggle notebook | GPU | `exp4_raw_*.csv` |
| Tables and figures, Exp 1-4 | `python scripts/analyze_tonight.py` | CPU | see below |
| Exp 2 post-hoc split | `python scripts/posthoc_language_vs_romanizing.py` | CPU | `table3b_posthoc_language_vs_romanizing.csv` |
| Exp 4 vs Exp 2 | `python scripts/exp4_vs_exp2.py` | CPU | `table6b_...`, `table6c_...`, `table6d_...` |
| Exp 3 results workbook | `python scripts/exp3_results.py` | CPU (internet optional) | `Exp3_Results.xlsx`, `table7_...`, `table8_...`, `table9_...`, `table10_...` |
| Generator pilot | `python scripts/generator_pilot_summary.py` | CPU | `table5_generator_pilot.csv` |

### Experiment 1: token tax

```
python scripts/exp1_token_tax.py
```

It takes the Belebele passage and question that exist in all 16 configurations and tokenizes them with each tokenizer. It reports tokens relative to English, tokens per word, characters per token, and the share of tokens that are not a whole character (`exp1_token_tax.csv`). It also counts vocabulary entries per Indic script (`exp1b_vocab_coverage.csv`). Besides the five study models it tries Sarvam-M, DeepSeek-V3, Krutrim-2 and the GPT-4o encoding (`tiktoken` `o200k_base`). A tokenizer that fails to load is skipped with a message.

### Kaggle notebook: Experiments 2, 3 (accuracy) and 4

The model runs for Experiments 2, 3 and 4 use `notebooks/kaggle_notebook.ipynb` on a Kaggle GPU (GPU T4 x2, internet on). To run it:

1. Create a **private** Kaggle dataset containing only the stimulus file (`data/private/stimuli_45/stimuli.csv`, or the pre-review set `data/private/stimuli_45_prereview/stimuli.csv`) and add it to the notebook as input. Experiment 3 reads the first `stimuli.csv` it finds under `/kaggle/input`.
2. In cell 2, choose the models and which experiments to run (`RUN_EXP2, RUN_EXP3, RUN_EXP4`), the Experiment 2 languages and the number of questions (`N2 = 300`) and passages (`N4 = 200`).
3. Run all cells. Each model is downloaded, run and deleted before the next one, so the disk does not fill up.
4. Download the `exp2_raw_*.csv`, `exp3_raw_*.csv` and `exp4_raw_*.csv` files from `/kaggle/working` and copy them into `results/` (keep earlier runs in a separate folder: the analysis scripts read fixed file names).

The notebook loads the models without a pinned revision; the revisions used in the study are listed under "Reproducibility notes". The analysis scripts expect these columns:

| File | Columns |
|---|---|
| `exp2_raw_*.csv` | `model`, `lang`, `link`, `qnum`, `correct` |
| `exp3_raw_*.csv` | `model`, `item_id`, `condition`, `pred`, `correct`, `n_input_tokens` |
| `exp4_raw_*.csv` | `model`, `lang`, `layer`, `retrieval_top1` |

`model` must be one of `Qwen3-8B`, `Llama-3.1-8B`, `Gemma-3-4B`, `Mistral-7B-v0.3`, `Sarvam-1`. These names match the tokenizer names in Experiment 1, and `analyze_tonight.py` joins on them. The analysis code expects Experiment 2 to cover English plus Hindi, Bengali, Urdu and Nepali in Roman and native script. It expects Experiment 4 to cover Hindi, Bengali and Urdu.

### Experiment 3: tokenizer metrics

Run `measure_tokenizers.py` once per model, on the reviewed 45-item file:

```
python scripts/measure_tokenizers.py --input data/private/stimuli_45/stimuli.csv --output results/exp3_45_tok_Qwen3-8B.csv --model Qwen/Qwen3-8B@b968826d9c46dd6066d109eabc6255188de91218
python scripts/measure_tokenizers.py --input data/private/stimuli_45/stimuli.csv --output results/exp3_45_tok_Llama-3.1-8B-Instruct.csv --model unsloth/Llama-3.1-8B-Instruct@4699cc75b550f9c6f3173fb80f4703b62d946aa5
python scripts/measure_tokenizers.py --input data/private/stimuli_45/stimuli.csv --output results/exp3_45_tok_gemma-3-4b-it.csv --model unsloth/gemma-3-4b-it@bf46152c47f5dd20b896357cb51abc4c03b8ee8c
python scripts/measure_tokenizers.py --input data/private/stimuli_45/stimuli.csv --output results/exp3_45_tok_Mistral-7B-Instruct-v0.3.csv --model mistralai/Mistral-7B-Instruct-v0.3@c170c708c41dac9275d15a8fff4eca08d52bab71
python scripts/measure_tokenizers.py --input data/private/stimuli_45/stimuli.csv --output results/exp3_45_tok_sarvam-1.csv --model sarvamai/sarvam-1@e9607337286ddf496d4a2562b194e489dcf3feea
```

Keep these file names: `exp3_results.py` takes the model name from the part after `tok_`. The script resolves the revision after `@` to a commit SHA and writes it to the `tokenizer_revision` column. For each prompt it records plain and chat-template token counts, and for the Hindi spans the token count, fertility (tokens per word), single-token retention and characters per token.

### Analysis

```
python scripts/analyze_tonight.py
python scripts/posthoc_language_vs_romanizing.py
python scripts/exp4_vs_exp2.py
python scripts/exp3_results.py
python scripts/generator_pilot_summary.py
python scripts/agreement.py
```

- `analyze_tonight.py` needs `exp1_token_tax.csv`. The Experiment 2, 3 and 4 parts run only if the matching raw files are in `results/`. It writes:
  - Exp 1: `table1_token_tax.csv`, `fig1_token_tax.png`.
  - Exp 2: `table2_accuracy.csv`, `fig2_accuracy.png`. Also `table3_language_vs_script.csv` and `fig3_language_vs_script.png`: English to Romanized, then Romanized to native script, paired by question, with bootstrap 95% CI and exact McNemar test with Holm correction. Also `table4_tax_vs_accuracy.csv` and `fig4_tax_vs_accuracy.png` (Spearman correlation).
  - Exp 3: `table5_pilot_ABC.csv`, `table7_codemixed_paired.csv`.
  - Exp 4: `table6_alignment.csv` (highest top-1 retrieval over all layers, per model and language), `fig5_alignment_by_layer.png`.
- `posthoc_language_vs_romanizing.py` needs `table2_accuracy.csv`. It splits the same accuracies the other way (English to native script, then native script to Roman). It was chosen after seeing the Experiment 2 results, so report it as post-hoc.
- `exp4_vs_exp2.py` needs `table2_accuracy.csv`, `table6_alignment.csv` and `exp4_raw_*.csv`. It correlates alignment with the accuracy drop (Spearman, pooled over models) and summarises alignment by relative layer depth.
- `exp3_45pre_accuracy.py <folder>` reads `exp3_raw_*.csv` from a separate download folder (for example `results/kaggle_exp3_45pre_2026-12-12`, the 45-item run before human review) and writes `table5_45pre_ABC.csv` and `table7_45pre_codemixed_paired.csv` (paired steps per model, bootstrap CI, McNemar, Holm), leaving the pilot tables untouched.
- `exp3_results.py` reads `data/private/stimuli_45/stimuli.csv`, `exp3_raw_*.csv` and `exp3_45_tok_*.csv`. It writes `Exp3_Results.xlsx` (sheets Runs, Summary, Paired Deltas, Item CMI QC, Paired Stats, Regression, Case Studies), `table8_summary.csv`, `table9_regression.csv` (logistic GEE clustered by item: correct ~ condition + token inflation + model), `table10_cases.csv` and `table7_codemixed_paired.csv`. It downloads tokenizers only to show token pieces in the case studies, and skips that part if the download fails. Other inputs:

  ```
  python scripts/exp3_results.py data/private/stimuli.csv "results/exp3_tok_*.csv"   # 10-item pilot
  python scripts/exp3_results.py data/private/stimuli_45_prereview/stimuli.csv      # preliminary, before review
  ```

- Run `exp3_results.py` after `analyze_tonight.py`. Both write `table7_codemixed_paired.csv`, and the later run overwrites the earlier one.
- `generator_pilot_summary.py` and `agreement.py` read `Generator_Review_Pilot_WORKING.xlsx` in `outputs/`. The first writes mean scores per generator, weighted kappa, review-gate passes and the generator decision. The second prints weighted kappa and within-one-point agreement for the same workbook.

### Local pipeline (alternative to Kaggle)

These earlier scripts run models locally and analyse their output. A GPU is needed in practice for 4-8B models. The output format differs from the Kaggle `exp3_raw_*.csv` files, so `exp3_results.py` does not read it.

```
python scripts/measure_tokenizers.py --input data/private/stimuli.csv --output data/private/tokenization.csv --model Qwen/Qwen3-8B@b968826d9c46dd6066d109eabc6255188de91218
python scripts/run_local_models.py --input data/private/stimuli.csv --output data/private/model_runs.csv --model Qwen/Qwen3-8B@b968826d9c46dd6066d109eabc6255188de91218
python scripts/analyze_results.py --input data/private/model_runs.csv --output-dir data/private/analysis
python scripts/analyze_tokenizer_accuracy.py --tokenization data/private/tokenization.csv --results data/private/model_runs.csv --output data/private/analysis/tokenizer_accuracy_associations.csv
```

Repeat `--model` to add models. `run_local_models.py` uses each model's chat template, greedy decoding and at most 64 new tokens. Every script above prints its options with `--help`.

## Tests

```
python -m unittest discover -s tests -v
```

The 9 tests need no downloads or API keys. They cover word counting in Romanized and Devanagari Hindi, Hindi-span fertility, the chat-template token count under transformers 5, and answer scoring. pytest is not a project dependency. If you install it, `python -m pytest -q` runs the same tests.

## Reproducibility notes

- **Seed 42** is used throughout: the item draw in `new_items.py source` and its continuation in `replace_broken_items.py`, and the bootstrap intervals in `analyze_tonight.py` and `exp3_results.py` (5,000 resamples) and `analyze_results.py` (10,000 resamples, `--seed 42`).
- **Model revisions used in the study** (Hugging Face commit SHAs):

  | Model | Repository | Revision |
  |---|---|---|
  | Qwen3-8B | `Qwen/Qwen3-8B` | `b968826d9c46dd6066d109eabc6255188de91218` |
  | Llama-3.1-8B | `unsloth/Llama-3.1-8B-Instruct` | `4699cc75b550f9c6f3173fb80f4703b62d946aa5` |
  | Gemma-3-4B | `unsloth/gemma-3-4b-it` | `bf46152c47f5dd20b896357cb51abc4c03b8ee8c` |
  | Mistral-7B-v0.3 | `mistralai/Mistral-7B-Instruct-v0.3` | `c170c708c41dac9275d15a8fff4eca08d52bab71` |
  | Sarvam-1 | `sarvamai/sarvam-1` | `e9607337286ddf496d4a2562b194e489dcf3feea` |

  Pass them as `repo@sha` to `measure_tokenizers.py` and `run_local_models.py`.
- **Revisions are not pinned inside the code itself.** `configs/models.yaml` has `revision: null` and lists an older candidate set. `measure_tokenizers.py` and `run_local_models.py` write the resolved commit SHA into every output row (`tokenizer_revision`, `model_revision`). `exp1_token_tax.py` and the case-study token pieces in `exp3_results.py` load the current version of each tokenizer, so their numbers can change if a model repository is updated.
- **Dataset revisions are not pinned.** The seed-42 draw is reproducible only while the Hugging Face datasets stay unchanged. `replace_broken_items.py` checks that its repeated draw matches `new_items_35.xlsx` and stops if it does not.
- `new_items.py`, `measure_tokenizers.py` and `run_local_models.py` normalise text to Unicode NFC. `measure_tokenizers.py` counts chat-template tokens with the system prompt "Answer the task directly. For multiple choice, return only the answer label."
- The decoding settings for Experiments 2-4 are in the Kaggle notebook.

## Privacy and data handling

`.gitignore` keeps these out of Git on purpose:

- `data/private/` and `outputs/` hold item text taken from Belebele, XNLI, MMLU and MMMLU, plus unpublished reviewer ratings and the generator blinding key. Benchmark licences differ, and the study protocol keeps benchmark text out of the public repository.
- `results/` holds raw model outputs, tables and figures. Some files contain prompt text (for example the Runs sheet of `Exp3_Results.xlsx`).
- `.env` files, model caches, logs and `*.jsonl` files.

These folders must be handed over separately from Git, with access limited to the lab. Never commit a Hugging Face token or API key.

## Known gaps

- `configs/models.yaml` is out of date (older candidate models); the revisions actually used are listed under "Reproducibility notes".
- The Kaggle notebook and `exp1_token_tax.py` load the latest model revisions rather than the pinned ones.
- There is no licence file.

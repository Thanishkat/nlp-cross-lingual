# English–Hindi Code-Switching and Tokenizer Fragmentation in Large Language Models

[![Tests and reproduction](https://github.com/Thanishkat/nlp-cross-lingual/actions/workflows/reproduce.yml/badge.svg)](https://github.com/Thanishkat/nlp-cross-lingual/actions/workflows/reproduce.yml)

Code, raw model outputs and analysis for a study of where large language models lose accuracy in Indian languages: in the language itself, or in the script it is written in.

**Thanishka Thatikonda and Ayush Agarwal** · BITS Pilani, Pilani Campus · December 2026

**Contents:** [Overview](#overview) · [Research questions](#research-questions) · [Method](#method) · [Main results](#main-results) · [Repository structure](#repository-structure) · [Setup](#setup) · [Reproducing the results](#reproducing-the-results) · [Data and privacy](#data-and-privacy) · [Limitations](#limitations) · [Related work](#related-work) · [Citation](#citation)

## Overview

Large language models (LLMs) are less accurate in Indian languages than in English, and their tokenizers split Indian scripts into many more pieces than English text. This project asks where the loss comes from, and separates the language from the script it is written in. Most of the evidence comes from Belebele, a reading comprehension benchmark whose questions exist in English and in Indian languages written both in Roman letters and in their native scripts. A small set of English and Hindi code-mixed items, built for this project, tests the same question inside single sentences.

Experiments 1, 2 and 4 are complete. Experiment 3 is preliminary, since 35 of its 45 items still await review by two bilingual raters. Because the five models differ in more than their tokenizers, the relations reported here are associations rather than causal effects.

## Research questions

| | Question | Experiment |
|---|---|---|
| RQ1 | How large is the token tax for each tokenizer, language and script, and does vocabulary coverage explain it? | Exp 1: 9 tokenizers (8 distinct), 16 versions of Belebele |
| RQ2 | How much accuracy is lost to the change of language, and how much to the change of script? | Exp 2: 5 models, 11 versions, the same 300 questions |
| RQ3 | Do the token tax and the internal alignment with English track that loss? | Exp 2 with Exp 4: how often a passage's hidden state is closest to its own English translation, at every layer (200 passages, 7 versions) |
| RQ4 | Does the same pattern hold inside code-mixed English and Hindi sentences? | Exp 3: 45 items, each in English (A), with about 30% Hindi in Roman letters (B), and with the same Hindi in Devanagari (C) |

Five open models are compared. Four are instruction tuned (Qwen3-8B, Llama-3.1-8B-Instruct, Gemma-3-4B-it and Mistral-7B-Instruct-v0.3), and the fifth, Sarvam-1, is a base model trained for Indian languages.

## Method

**Token tax (Exp 1).** Each tokenizer encodes the same Belebele passages in every language and script version. The token tax of a version is the number of tokens it needs divided by the number needed for the English passages. The vocabulary of each tokenizer is also scanned to count the entries written in each script.

**Accuracy (Exp 2 and 3).** Each question is given to the model with its passage, the four options and the instruction "Answer with only the letter A, B, C, or D." The four instruction tuned models receive it through their own chat template, and Sarvam-1, a base model, as plain text ending in "Answer:". The model is run once on the prompt, and its answer is the option whose letter receives the highest score for the next token, so no text is generated and no answer has to be parsed. Exp 2 uses the same 300 Belebele questions in all 11 versions, so every comparison is paired by question.

**Code-mixed items (Exp 3).** Each item is a benchmark question (from Belebele, XNLI or MMMLU) written three ways. English stays the main language, and about 30% of the words are replaced by Hindi. Version B writes those Hindi words in Roman letters and version C writes the same words in Devanagari, so B and C differ only in script. An invented example, not taken from the item set:

| Version | Sentence |
|---|---|
| A, English | Many students in the village walk to school every morning. |
| B, Romanized Hindi | Many students in the gaon walk to school har subah. |
| C, Devanagari | Many students in the गाँव walk to school हर सुबह. |

The amount of mixing is checked with the code-mixing index (CMI), and two bilingual reviewers rate each B and C version for meaning, answer, naturalness and script before an item is included.

**Alignment with English (Exp 4).** Each passage is passed through the model, and its hidden states are averaged over tokens at every layer. After centring each language's vectors, a passage counts as aligned at a layer if its closest English passage, by cosine similarity, is its own translation. The score is the share of 200 passages for which this holds.

**Statistics.** Accuracy differences are paired by question or item. They are reported with 95% bootstrap intervals (5,000 resamples, seed 42) and exact McNemar tests, with Holm correction across each family of tests. Associations across models and versions use Spearman's rank correlation.

**Compute.** Exp 1 runs on a laptop CPU. Exp 2, 3 and 4 ran in a Kaggle notebook on two T4 GPUs, one model at a time, in full 32 bit precision.

## Main results

1. Tokenizers tax Indian scripts very unevenly. Devanagari Hindi needs between 1.13 (Sarvam-1) and 4.51 (Mistral-7B) times the tokens of English, and the spread follows the number of vocabulary entries each tokenizer has for the script. Romanized Hindi costs 1.62 to 2.07 times English with every tokenizer.
2. Models do worst on Romanized text. Moving from English to Romanized Hindi, Bengali, Urdu or Nepali loses 0.12 to 0.54 accuracy, significant in all 20 model and language pairs after Holm correction. Writing the same text in its native script wins back 0.10 to 0.35, significant in 14 of 20. Romanized text scores below the native script in 19 of 20 pairs, even though it often needs fewer tokens.
3. Token count alone does not account for the loss. Across 50 model and version pairs the token tax does not track the change in accuracy (Spearman ρ = −0.12, p = 0.40). Versions that align worse with English inside the model tend to lose more accuracy, but the association is weak (ρ = 0.35, p = 0.055, 30 pairs).
4. The code-mixed items point the same way, but the evidence is weak so far. On all 45 items, Romanized Hindi lowers accuracy for four of five models and Devanagari wins it back for four, but no step is significant after Holm correction.

![Accuracy change for the language step and the script step, for each model and language](results/fig3_language_vs_script.png)

*Accuracy change for the language step (English to Romanized, blue) and the script step (Romanized to native script, orange), with 95% bootstrap intervals, on the same 300 questions.*

The tables behind every number are in [`results/`](results/README.md).

## Repository structure

```
notebooks/kaggle_notebook.ipynb   GPU notebook for the model runs of Exp 2, 3 and 4
scripts/                          experiment and analysis scripts (listed below)
src/crosslingual/                 package: tokenizer metrics, answer scoring, local inference, CSV input and output
tests/                            unit tests that need no downloads
results/                          raw model outputs, tables and figures (described in results/README.md)
docs/REPRODUCING.md               full reproduction guide: data, item construction and every experiment
```

`data/private/` and `outputs/` are not tracked, and neither are the token files in `results/` that contain prompt text (see [Data and privacy](#data-and-privacy)).

Scripts used for the reported results:

| Script | Role |
|---|---|
| `exp1_token_tax.py` | Exp 1: token tax and vocabulary coverage for each tokenizer |
| `notebooks/kaggle_notebook.ipynb` | Exp 2, 3 and 4: model runs, one raw file per model |
| `analyze_experiments.py` | Tables and figures for Exp 1, 2 and 4 and the Exp 3 pilot: bootstrap intervals, exact McNemar tests, Holm correction, Spearman correlations |
| `exp4_vs_exp2.py` | Alignment against the loss in accuracy, and alignment by layer depth |
| `posthoc_language_vs_romanizing.py` | The reverse split of the accuracy loss (a post hoc analysis) |
| `measure_tokenizers.py` | Token counts for each prompt and each Hindi span, at a given model commit |
| `exp3_45pre_tokens.py`, `exp3_45pre_accuracy.py` | Exp 3 token cost and accuracy on the 45 items before review |
| `new_items.py`, `replace_broken_items.py`, `export_workbook_prompts.py` | Construction of the code-mixed items: seeded draw, automatic checks, reviewer files and the inclusion rule |
| `generator_pilot_summary.py`, `agreement.py` | Generator pilot: reviewer scores, agreement and the choice of generator |

`exp3_results.py` is the planned analysis of the 45 items once they are reviewed, including a regression on token inflation; it has not yet been run on final data. `run_local_models.py`, `analyze_results.py` and `analyze_tokenizer_accuracy.py` form an earlier local pipeline that can replace the Kaggle notebook.

## Setup

Python 3.10 or newer is required.

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e .
python -m unittest discover -s tests
```

On Linux or macOS, activate the environment with `source .venv/bin/activate`. The 15 unit tests cover word counting in Romanized and Devanagari Hindi, span matching and fertility, token counts with the chat template and answer scoring, and check that the reported accuracy, code-mixed and alignment tables agree with the raw model outputs. Some model repositories ask users to accept their terms on the Hugging Face website; the scripts then read a token from the `HF_TOKEN` environment variable (see `.env.example`).

## Reproducing the results

The analysis scripts read only the raw model outputs in `results/`, so the tables and figures can be rebuilt on a CPU, without a GPU or any private file:

```powershell
python scripts/analyze_experiments.py
python scripts/exp4_vs_exp2.py
python scripts/posthoc_language_vs_romanizing.py
python scripts/exp3_45pre_accuracy.py results/kaggle_exp3_45pre_2026-12-12
```

The same steps run on GitHub Actions after every push ([`reproduce.yml`](.github/workflows/reproduce.yml)): the unit tests, the four analysis scripts, and a check that every rebuilt table matches the committed one.

The output below was recorded on 12 December 2026: the unit tests pass, and the Exp 3 accuracy table is rebuilt from the raw Kaggle predictions.

![Console output of the unit tests and the Exp 3 accuracy script](docs/example_run.png)

Rerunning the models (Exp 1 on a CPU, Exp 2 to 4 on two Kaggle T4 GPUs) and rebuilding the code-mixed items are described step by step in [docs/REPRODUCING.md](docs/REPRODUCING.md). The study used these model commits:

| Model | Hugging Face repository | Commit |
|---|---|---|
| Qwen3-8B | `Qwen/Qwen3-8B` | `b968826d9c46dd6066d109eabc6255188de91218` |
| Llama-3.1-8B | `unsloth/Llama-3.1-8B-Instruct` | `4699cc75b550f9c6f3173fb80f4703b62d946aa5` |
| Gemma-3-4B | `unsloth/gemma-3-4b-it` | `bf46152c47f5dd20b896357cb51abc4c03b8ee8c` |
| Mistral-7B-v0.3 | `mistralai/Mistral-7B-Instruct-v0.3` | `c170c708c41dac9275d15a8fff4eca08d52bab71` |
| Sarvam-1 | `sarvamai/sarvam-1` | `e9607337286ddf496d4a2562b194e489dcf3feea` |

`measure_tokenizers.py` and `run_local_models.py` accept `repository@commit` and record the commit in every output row. The Kaggle notebook and `exp1_token_tax.py` load the latest revision of each model, so a rerun can differ slightly if a repository has changed since.

## Data and privacy

The benchmarks are public and are loaded from Hugging Face: Belebele, XNLI, MMLU and MMMLU. The code-mixed items are derived from their text, so the items, the item workbooks, the reviewer ratings and the generator blinding key are kept in `data/private/` and `outputs/`, which Git ignores. Everything tracked in `results/` holds numbers, item IDs and answer letters only. The private files are available on request.

## Limitations

These are discussed in more detail in the project report.

- Accuracy is read from the probabilities of the answer letters, and some models strongly prefer one letter: Mistral-7B answers "A" for 92% of Romanized Hindi questions. Reruns with shuffled options are planned.
- Belebele's Romanized versions use one standard spelling per word, unlike Romanized Hindi typed by real users.
- The five models are small (2B to 8B parameters), and Sarvam-1 is a base model while the other four are instruction tuned.
- The split into a language step and a script step depends on the order of the steps.
- The alignment results use each model's best layer, chosen after seeing the results.
- Exp 3 rests on 45 items drafted by an LLM under fixed rules, and 35 of them still await review by two raters.

## Related work

- Bandarkar et al. (2024), [The Belebele Benchmark: a Parallel Reading Comprehension Dataset in 122 Language Variants](https://arxiv.org/abs/2308.16884). The benchmark used in Exp 1, 2 and 4.
- Husain et al. (2024), [RomanSetu: Efficiently Unlocking Multilingual Capabilities of Large Language Models via Romanization](https://arxiv.org/abs/2401.14280). Uses Romanized text as a bridge for Indian languages.
- Petrov et al. (2023), [Language Model Tokenizers Introduce Unfairness Between Languages](https://arxiv.org/abs/2305.15425), and Ahia et al. (2023), [Do All Languages Cost the Same? Tokenization in the Era of Commercial Language Models](https://arxiv.org/abs/2305.13707). Measure the token tax across languages.
- Zhang et al. (2023), [Multilingual Large Language Models Are Not (Yet) Code-Switchers](https://arxiv.org/abs/2305.14235), and Khanuja et al. (2020), [GLUECoS: An Evaluation Benchmark for Code-Switched NLP](https://arxiv.org/abs/2004.12376). Evaluate models on code-switched text.
- Wendler et al. (2024), [Do Llamas Work in English? On the Latent Language of Multilingual Transformers](https://arxiv.org/abs/2402.10588). Studies how hidden states relate to English, as Exp 4 does.

The full reference list, with a comparison against each study, is in the project report.

## Citation

If you use this code or the results, please cite:

```bibtex
@misc{thatikonda2026codeswitching,
  title        = {English--Hindi Code-Switching and Tokenizer Fragmentation in Large Language Models},
  author       = {Thatikonda, Thanishka and Agarwal, Ayush},
  year         = {2026},
  howpublished = {\url{https://github.com/Thanishkat/nlp-cross-lingual}},
  note         = {Project report, BITS Pilani, Pilani Campus}
}
```

## Acknowledgements

The project was supervised by Prof. Yashvardhan Sharma. Two bilingual volunteers reviewed the pilot items. Claude (Anthropic) drafted the code-mixed items under fixed rules, after a blind comparison with GPT (OpenAI), and was used as a coding and writing assistant. Every reported number is produced by the scripts in this repository.

## Licence

No licence has been chosen yet. Please ask before reusing the code.

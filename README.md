# Cross-Lingual Evaluation of LLMs on Indian Code-Mixed Inputs

This project studies how language mixing, script, and tokenizer behavior relate to language-model accuracy and context efficiency on matched English-Hindi benchmark items. It is grounded in several complementary research areas: Indic-language resources and evaluation, multilingual generation benchmarks, code-switched reasoning evaluation, and tokenizer fairness. No single paper defines the project.

Two foundational Indic studies motivate the broader design: [Towards Leaving No Indic Language Behind](https://aclanthology.org/2023.acl-long.693/) develops Indic corpora, the IndicXTREME benchmark, and IndicBERT v2, and reports tokenizer fertility as one diagnostic; [IndicGenBench](https://aclanthology.org/2024.acl-long.595/) evaluates generation across 29 Indic languages and relates token fertility to the number of examples that fit in a context window. Our project adds a controlled English / Romanized Hindi / Devanagari Hindi comparison and measures exact model-tokenizer pairs where tokenizer access permits. See [the synthesis and proposed study](docs/indic_papers_synthesis.md).

The code-switching methods in [Lost in the Mix](https://aclanthology.org/2026.acl-long.2080/) inform stimulus construction and matched evaluation, but this project is not a one-paper replication. The proposed contribution is to test, on human-reviewed matched items, how script and Hindi insertion affect accuracy and token/context burden, and whether fragmentation is associated with errors after accounting for item and model differences.

## Current Research Questions

The current A/B/C pilot asks:

- **B−A:** Does adding Romanized Hindi in an English matrix change accuracy?
- **C−B:** Does the same Hindi content in Devanagari vs Roman script change accuracy?
- **Fragmentation:** Are Hindi-span token fertility, single-token retention, characters per token, or prompt token inflation associated with item accuracy?

These are paired contrasts on the same source items, not a broad script main effect. The current evaluation uses the selected 45-item / 135-prompt set, developed from the earlier 10-item / 30-prompt construction pilot. Tokenization measurements for the four selected models are complete. Accuracy and generator-review results still need to be entered and analyzed from the spreadsheets; no performance outcome is claimed here. Broader naturalistic Hinglish, Telugu-English, or high-volume data are later phases after the controlled Hindi-English analysis and licensing review.

Stimulus construction has a per-item code-mixing index (CMI) gate: target 0.30 ± 0.02 (inclusive range 0.28–0.32), calculated as `1 − max(English words, Hindi words) / (English words + Hindi words)` on manipulated stimulus fields only. Count whitespace-delimited lexical tokens after stripping edge punctuation; exclude tokens containing numerals and fixed instructions, labels, answer options, and punctuation. Count established Hindi borrowings in designated Hindi spans as Hindi. Every item must pass individually; the batch mean does not replace this gate. B and C use the same aligned Hindi spans and switch locations. This is the project's construction rule, separate from the tokenizer fragmentation measures.

## Repo Map

- `docs/source_notes.md`: paper and pilot source notes, including current review status.
- `docs/lost_in_mix_methods_hypotheses.md`: ECT/MLF, noun-token, ratio-token, and project-adaptation notes.
- `docs/paper_full_reading_notes.md`: end-to-end notes on the ACL 2026 paper.
- `docs/en_hi_replication_protocol.md`: A/B/C English-Hindi pilot protocol.
- `docs/research_design.md`: research questions, metrics, and language expansion phases.
- `docs/dataset_acquisition_plan.md`: candidate datasets, provenance, and review gates.
- `data/dataset_manifest_template.csv`: schema for the large paired dataset.
- `data/prompts/seed_intent_matched_prompts.tsv`: first prompt set across English, Hindi, Hinglish, Telugu, and Telugu-English mix.
- `experiments/experiment_log_template.csv`: template for recording model outputs and scores.
- `experiments/en_hi_replication_matrix.csv`: planned English-Hindi experiment conditions.
- `docs/lost_in_mix_acl2026_review.md`: full-paper methods/results/limitations review.
- `docs/new_literature_and_novelty.md`: tokenizer, informal Hindi, code-mixing, and research-gap reading list.
- `docs/indic_papers_synthesis.md`: close reading of the two professor-shared Indic papers, research implications, and a staged publication plan.
- `configs/models.yaml`: candidate model registry; exact revisions must be frozen before runs.
- `src/crosslingual/`: tokenizer measurements, local inference, answer parsing, and file I/O.
- `scripts/`: command-line entry points for tokenizer measurement, local evaluation, and summary analysis.
- `scripts/analyze_tokenizer_accuracy.py`: exploratory prompt-level tokenizer/accuracy associations.
- `scripts/export_workbook_prompts.py`: exports approved condition-level prompts from the private workbook; it enforces the human-review gate.
- `data/private/Hinglish_Tokenizer_Evaluation.xlsx`: local working tracker with the attached 10-item batch and 35 clearly blank expansion slots (not committed).
- `data/private/`: local workbook and source text; excluded from Git because benchmark licenses vary.

## Project Status and Planned Work

### Completed in the current phase

- Selected a 45-item / 135-prompt English-Hindi A/B/C evaluation set based on the earlier 10-item / 30-prompt construction pilot.
- Completed tokenizer measurements for four selected models.
- Completed the two-reviewer Claude-versus-GPT stimulus review; ratings and adjudications will be summarized in the project tracker.

These statements describe work completed; they do not imply a performance finding. Results should be reported after the analysis is entered and checked.

### Planned analysis and extensions

1. Summarize model accuracy by benchmark, A/B/C condition, and model; compare the paired A–B and B–C conditions; and report invalid or unparseable responses with uncertainty estimates.
2. Analyze whether item-level tokenizer fragmentation measures are associated with accuracy while accounting for matched items and model differences. Treat these as associations unless the design supports causal claims.
3. Extend the model panel with DeepSeek and Sarvam where tokenizer and model access permit. Record exact identifiers, immutable revisions when available, access route, and evaluation date, and use the same fixed items and protocol.
4. Consider Marathi after analyzing the Hindi-English comparisons. Add Tamil, Telugu, or Kannada only after defining language-specific switch constraints and obtaining appropriate reviewer input.
5. Prepare the report or paper with the finalized protocol, data provenance, scoring procedure, analyses, limitations, and reproducibility record. Keep benchmark text, private worksheets, and outputs with unclear redistribution rights out of the public repository.

## Reproducibility workflow

These commands reproduce the pipeline for reruns and future model additions; they are not all remaining setup tasks. Install the project environment, then export only approved prompts:

```powershell
python -m pip install -e .
python scripts/export_workbook_prompts.py --workbook data/private/Hinglish_Tokenizer_Evaluation.xlsx --output data/private/stimuli.csv
python scripts/measure_tokenizers.py --input data/private/stimuli.csv --output data/private/tokenization.csv --model MODEL_ID@IMMUTABLE_SHA --model SECOND_MODEL_ID@IMMUTABLE_SHA
python scripts/run_local_models.py --input data/private/stimuli.csv --output data/private/model_runs.csv --model MODEL_ID@IMMUTABLE_SHA --model SECOND_MODEL_ID@IMMUTABLE_SHA
python scripts/analyze_results.py --input data/private/model_runs.csv --output-dir data/private/analysis
python scripts/analyze_tokenizer_accuracy.py --tokenization data/private/tokenization.csv --results data/private/model_runs.csv --output data/private/analysis/tokenizer_accuracy_associations.csv
```

The example commands require replacing each model ID and SHA with selected checkpoints. The starter candidates in `configs/models.yaml` are unselected. Hosted GPT/Claude evaluation adapters remain a follow-up decision; the model registry records the provider and model-version fields needed for a separately pinned hosted track.

## Reproducibility and data handling

The public repository should contain code, protocols, schemas, and source identifiers. Keep licensed benchmark text, local workbooks containing source questions, model outputs, and API usage logs outside version control unless each dataset's redistribution terms have been checked. Copy `.env.example` to `.env` locally; never commit credentials. Freeze immutable model and tokenizer revisions, prompt templates, decoding settings, Unicode normalization, and run dates before collecting results.


## Tests

The unit tests need no model downloads or API keys:

```bash
python -m unittest discover -s tests -v
```

They cover word counting in Romanized and Devanagari Hindi (combining vowel signs and virama stay inside one word), span-level fertility, and answer scoring.


# Results

Outputs of the four experiments, as used in the final presentation and report (12 Dec 2026). Files hold numbers, item IDs and answer letters only, no benchmark text. Token files with one row per prompt (`exp3_*tok_*.csv`) contain prompt text and are kept out of the repository.

| Experiment | Raw outputs | Tables | Figures |
|---|---|---|---|
| Exp 1, token tax (9 tokenizers, 16 versions, 900 questions) | `exp1_token_tax.csv`, `exp1b_vocab_coverage.csv` | `table1_token_tax.csv` | `fig1_token_tax.png` |
| Exp 2, accuracy (5 models, 11 versions, 300 questions) | `exp2_raw_*.csv` | `table2_accuracy.csv`, `table3_language_vs_script.csv`, `table3b_*`, `table4_tax_vs_accuracy.csv` | `fig2` to `fig4` |
| Exp 3, code-mixed A/B/C, 10-item reviewed pilot | `exp3_raw_*.csv` | `table5_generator_pilot.csv`, `table5_pilot_ABC.csv`, `table7_codemixed_paired.csv` | |
| Exp 3, all 45 items, **before human review** | `kaggle_exp3_45pre_2026-12-12/exp3_raw_*.csv` | `table5_45pre_ABC.csv`, `table7_45pre_codemixed_paired.csv`, `table7b_45pre_tokens.csv` | |
| Exp 4, alignment (200 passages, 7 versions, every layer) | `exp4_raw_*.csv` | `table6_alignment.csv`, `table6b` to `table6d` | `fig5_alignment_by_layer.png` |

The `kaggle_*` folders are the files exactly as downloaded from each Kaggle run. The 45-item Exp 3 results are preliminary: the 35 new items passed the automated checks, and their review by two raters is pending.

Raw columns: `gold` = correct letter, `pred` = the letter with the highest next-token probability, `correct` = 1/0, `n_input_tokens` = prompt length. Exp 4: `retrieval_top1` = share of passages whose nearest English passage at that layer is their own translation.

"""Post hoc analysis (chosen after seeing the Exp 2 results; not part of the planned tests).

The planned split (table3) is English -> Romanized ("language step"), then Romanized -> native script
("script step"). This splits the same three accuracies the other way:
    language alone  = English -> the same language in its own script
    Romanizing alone = own script -> Roman letters
No new data and no significance tests: report it as a post-hoc observation only.
Run after analyze_experiments.py:  .venv\\Scripts\\python scripts\\posthoc_language_vs_romanizing.py
"""
import pandas as pd

R = "results/"
acc = pd.read_csv(R + "table2_accuracy.csv", index_col=0)
NATIVE = {"hin": "hin_Deva", "ben": "ben_Beng", "urd": "urd_Arab", "npi": "npi_Deva"}
rows = []
for fam, native in NATIVE.items():
    for m in acc.index:
        eng, nat, rom = acc.loc[m, "eng_Latn"], acc.loc[m, native], acc.loc[m, fam + "_Latn"]
        rows.append(dict(model=m, language=fam, acc_english=eng, acc_native=nat, acc_romanized=rom,
                         language_alone=nat - eng, romanizing_alone=rom - nat,
                         romanizing_at_least_as_costly=abs(rom - nat) >= abs(nat - eng)))
out = pd.DataFrame(rows)
out.round(3).to_csv(R + "table3b_posthoc_language_vs_romanizing.csv", index=False)
print(out.round(3).to_string(index=False))
print(f"POST-HOC: Romanizing costs at least as much as the language change in "
      f"{int(out.romanizing_at_least_as_costly.sum())} of {len(out)} model-language pairs")

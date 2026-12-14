"""Consistency checks on the committed result tables: each reported number agrees with the raw model outputs.

Run from the repository root:
    python -m unittest discover -s tests -v
"""

import glob
import os
import unittest

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "results")


def read(name):
    return pd.read_csv(os.path.join(R, name))


def raw(pattern):
    return pd.concat(pd.read_csv(f) for f in sorted(glob.glob(os.path.join(R, pattern))))


class AccuracyTableTests(unittest.TestCase):
    def test_table2_matches_raw_answers(self):
        r = raw("exp2_raw_*.csv")
        self.assertTrue((r.groupby(["model", "lang"]).size() == 300).all())
        self.assertTrue((r.correct == (r.pred == r.gold).astype(int)).all())
        acc = read("table2_accuracy.csv").set_index("model")
        expected = r.pivot_table(index="model", columns="lang", values="correct", aggfunc="mean")
        diff = (acc - expected[acc.columns]).abs().max().max()
        self.assertLess(diff, 0.0006)            # table is rounded to 3 decimals

    def test_table3_intervals_and_p_values(self):
        t = read("table3_language_vs_script.csv")
        self.assertEqual(len(t), 40)
        self.assertTrue((t.n_paired == 300).all())
        self.assertTrue(((t.ci_low <= t.delta + 1e-9) & (t.delta <= t.ci_high + 1e-9)).all())
        self.assertTrue((t.p_holm >= t.p_mcnemar - 1e-9).all())
        self.assertTrue(t[["p_mcnemar", "p_holm"]].le(1).all().all())


class CodeMixedTableTests(unittest.TestCase):
    def test_45_item_counts_match_raw_answers(self):
        r = raw(os.path.join("kaggle_exp3_45pre_2026-12-12", "exp3_raw_*.csv"))
        t5 = read("table5_45pre_ABC.csv").set_index("model")
        counts = r.pivot_table(index="model", columns="condition", values="correct", aggfunc="sum")
        self.assertTrue((t5[["A", "B", "C"]] == counts[["A", "B", "C"]]).all().all())
        self.assertTrue((t5.n_items == 45).all())

    def test_delta_equals_gained_minus_lost(self):
        t = read("table7_45pre_codemixed_paired.csv")
        self.assertEqual(len(t), 15)
        self.assertTrue(((t.delta - (t.gained - t.lost) / t.n_items).abs() < 1e-3).all())
        self.assertTrue(((t.ci_low <= t.delta + 1e-9) & (t.delta <= t.ci_high + 1e-9)).all())
        self.assertTrue((t.p_holm >= t.p_mcnemar - 1e-9).all())


class AlignmentTableTests(unittest.TestCase):
    def test_table6_is_best_layer_retrieval(self):
        r = raw("exp4_raw_*.csv")
        self.assertTrue(r.retrieval_top1.between(0, 1).all())
        best = r.groupby(["model", "lang"]).retrieval_top1.max().unstack()
        t6 = read("table6_alignment.csv").set_index("model")
        self.assertLess((t6 - best[t6.columns]).abs().max().max(), 0.006)   # rounded to 2 decimals


if __name__ == "__main__":
    unittest.main()

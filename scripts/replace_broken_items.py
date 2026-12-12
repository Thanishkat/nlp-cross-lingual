"""Replace drawn items that are unusable, by continuing the same random draw (seed 42).

Rule (fixed on 12 Dec 2026, before any B/C was generated for the 35 new items):
an item is replaced only if
  (a) the benchmark item itself is broken: text cut off, or missing what is needed to answer, or
  (b) with names, numbers and formulas set aside, it cannot reach CMI 0.28-0.32 under the
      switching rules without breaking the rule that English stays the matrix language.
The replacement is the first item, in the continued seed-42 order, from the same benchmark
(XNLI: same label; MMMLU: a subject not already used) that passes both checks.

  python scripts/replace_broken_items.py candidates        # list the next picks, in order
  python scripts/replace_broken_items.py apply X M1 M2     # use XNLI pick X and MMMLU picks M1, M2 (1-based)
  python scripts/replace_broken_items.py replace-later NEW-024 E   # use XNLI entailment pick E for NEW-024

Later replacements (rule (b) found during generation, same rule): the generator is first asked to fix the
item; if it still cannot reach CMI 0.28-0.32, the item's span work is cleared and the item is replaced by the
first passing pick in the continued seed-42 order, drawn after this morning's picks.
"""
import random
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import new_items as ni  # noqa: E402

BROKEN = {  # item_id: (benchmark, reason)
    "NEW-027": ("XNLI", "premise is cut off mid-sentence in the source data; the official Hindi is cut off too"),
    "NEW-036": ("MMMLU", "the question is missing the equations needed to answer it"),
    "NEW-041": ("MMMLU", "the question is mostly predicate-logic formulas; 28-32% Hindi would mean switching almost all of its one English sentence"),
}
LATER = {  # item_id: (XNLI label, reason); replaced during generation, after the generator could not fix it
    "NEW-024": (0, "rule (b), found during generation: the item has 16 words; the only switchable units are a two-word prepositional phrase and the two "
                   "repetition adverbs, and every combination gives CMI 0.25 or at least 0.33. Three Claude attempts "
                   "gave CMI 0.357, 0.333 and 0.167 (the last made premise and hypothesis identical)."),
    "NEW-032": (2, "rule (b), found during generation: the check counts every word inside a span, so the allowed "
                   "switches (2-3, 3 and 5 words) give 5-8, 10 or 11 of 31 words and never 9 (CMI 0.28-0.32); two Claude attempts gave CMI 0.355 "
                   "and 0.323. Its official Hindi premise is also in Roman letters."),
    "NEW-044": ("MMMLU", "rule (b), found during generation: of the question's 23 words, a technical term (twice) and a "
                         "7-token label must stay English, and the check counts every word inside a "
                         "span; the phrase around the label gives CMI "
                         "0.417, and with the term and label outside the spans the switches the official translation "
                         "allows give at most 6 of 23 words (CMI 0.26). "
                         "Two Claude attempts: CMI 0.417, then 0.296 by its own count only by adding a word (not in the "
                         "official translation, breaks rule 3) and splitting a phrase around the label."),
}
LATER["NEW-018"] = ("Belebele", "rule (a), found during generation: the answer key is wrong in the source data. The gold option "
                    "(correct_answer_num 3, in eng_Latn and hin_Deva) contradicts the passage, which names the other "
                    "three options as present at the site and says only one of the seven wonders still stands. The span work had passed the check (kept as answers/NEW-018_giza_v1_claude.txt).")
SKIPPED_LATER = {"NEW-018": {}, "NEW-044": {}, "NEW-032": {}, "NEW-024": {  # candidates passed over, with the reason (judged before generation)
    "facebook/xnli test row 4085": "rule (a): the official Hindi premise is in Roman letters, not Devanagari, with a typo, so the Devanagari needed for C is missing",
    "facebook/xnli test row 4243": "rule (a): the official Hindi premise is in Roman letters, not Devanagari, so the Devanagari needed for C is missing",
}}
N_NEXT = 6
SKIPPED = {  # candidates passed over on the way, with the reason (judged on 12 Dec 2026, before any generation)
    "facebook/xnli test row 4512": "rule (a): premise ends in a cut-off quote (quotation marks lost); "
                                   "its official Hindi also mistranslates the premise",
    "jurisprudence::49": "rule (b): the question has only 8 words; with 'the' kept before the Hindi term (article rule), "
                         "no whole-unit switch gives CMI 0.28-0.32 (2 Hindi words = 0.25, 3 = 0.33)",
}


def redraw():
    """Repeat new_items.source() exactly, then return the generator and the pools it drew from."""
    from datasets import load_dataset
    from openpyxl import load_workbook
    rng = random.Random(42)
    master = load_workbook(ni.MASTER, read_only=True)
    used = " ".join(str(r[5] or "") for r in master["Prompt Tracker"].iter_rows(min_row=2, values_only=True))
    used_ids = " ".join(str(r[2] or "") for r in master["Human Review"].iter_rows(min_row=2, values_only=True))
    ids = []

    en, hd, hl = (load_dataset("facebook/belebele", c, split="test") for c in ("eng_Latn", "hin_Deva", "hin_Latn"))
    key = lambda r: (r["link"], r["question_number"])
    hd, hl = {key(r): r for r in hd}, {key(r): r for r in hl}
    by_link = {}
    for r in en:
        if (r["link"] not in used_ids and key(r) in hd and key(r) in hl
                and ni.words(r["flores_passage"]) + ni.words(r["question"]) <= 120):
            by_link.setdefault(r["link"], []).append(r)
    bele_drawn = rng.sample(sorted(by_link), 11)
    for link in bele_drawn:
        r = rng.choice(by_link[link])
        ids.append(f"{link}::q{r['question_number']}")

    xe = load_dataset("facebook/xnli", "en", split="test")
    xh = load_dataset("facebook/xnli", "hi", split="test")
    pools, hi_labels = {0: [], 1: [], 2: []}, xh["label"]
    for i, r in enumerate(xe):
        if (8 <= ni.words(r["premise"]) + ni.words(r["hypothesis"]) <= 40 and r["premise"] not in used
                and hi_labels[i] == r["label"]):
            pools[r["label"]].append(i)
    xnli_drawn = {}
    for lab in (0, 1, 2):
        xnli_drawn[lab] = rng.sample(pools[lab], 4)
        ids += [f"facebook/xnli test row {i}" for i in xnli_drawn[lab]]

    me = load_dataset("cais/mmlu", "all", split="test")
    mh = load_dataset("openai/MMMLU", "HI_IN", split="test")
    en_by, hi_by, cands = {}, {}, {}
    for r in me:
        en_by.setdefault(r["subject"], []).append(r)
    for r in mh:
        hi_by.setdefault(r["Subject"], []).append(r)
    for s, lst in en_by.items():
        if len(hi_by.get(s, [])) != len(lst):
            continue
        for k, (r, h) in enumerate(zip(lst, hi_by[s])):
            if (ni.LETTERS[int(r["answer"])] == str(h["Answer"]).strip() and 8 <= ni.words(r["question"]) <= 45
                    and r["question"] not in used):
                cands.setdefault(s, []).append((k, r, h))
    subjects = rng.sample(sorted(cands), 12)
    for s in subjects:
        k, r, h = rng.choice(cands[s])
        ids.append(f"{s}::{k}")
    return rng, ids, (xe, xh, pools, xnli_drawn), (cands, subjects), (by_link, bele_drawn, hd, hl, key)


def next_picks():
    rng, ids, (xe, xh, pools, xnli_drawn), (cands, subjects), (by_link, bele_drawn, hd, hl, key) = redraw()
    from openpyxl import load_workbook
    wb = load_workbook(ni.ITEMS, read_only=True)
    rows = list(wb["Items"].iter_rows(values_only=True))
    in_file = [r[rows[0].index("source_id")] for r in rows[1:]]
    if "Replacement log" in wb.sheetnames:              # undo logged replacements, newest first, to compare with the draw
        for r in reversed(list(wb["Replacement log"].iter_rows(min_row=2, values_only=True))):
            if str(r[0]).startswith("NEW-") and r[3] in in_file:
                in_file[in_file.index(r[3])] = r[1]
    if in_file != ids:
        sys.exit("The repeated draw does not match new_items_35.xlsx, so nothing was changed. Copy this message to Claude.")
    # continue the same generator: XNLI neutral first (NEW-027), then MMMLU (NEW-036, NEW-041)
    left = [i for i in pools[1] if i not in xnli_drawn[1]]
    xnli = []
    for i in rng.sample(left, N_NEXT):
        r, h = xe[i], xh[i]
        xnli.append(dict(dataset="XNLI", source_id=f"facebook/xnli test row {i}", gold_answer=ni.NLI[1],
                         A_prompt=ni.HEAD["XNLI"] + f"Premise: {r['premise']}\nHypothesis: {r['hypothesis']}",
                         hindi_reference=f"Premise: {h['premise']}\nHypothesis: {h['hypothesis']}"))
    mmmlu = []
    for s in rng.sample(sorted(set(cands) - set(subjects)), N_NEXT):
        k, r, h = rng.choice(cands[s])
        mmmlu.append(dict(dataset="MMMLU", source_id=f"{s}::{k}", gold_answer=ni.LETTERS[int(r["answer"])],
                          A_prompt=ni.HEAD["MMMLU"] + f"Question: {r['question']}\n"
                                   + "\n".join(f"{l}. {o}" for l, o in zip(ni.LETTERS, r["choices"])),
                          hindi_reference=f"प्रश्न: {h['Question']}\n" + "\n".join(f"{l}. {h[l]}" for l in ni.LETTERS)))
    # later replacements continue the same generator, after the picks above: XNLI entailment (NEW-024)
    left0 = [i for i in pools[0] if i not in xnli_drawn[0]]
    xnli_ent = []
    for i in rng.sample(left0, N_NEXT):
        r, h = xe[i], xh[i]
        xnli_ent.append(dict(dataset="XNLI", source_id=f"facebook/xnli test row {i}", gold_answer=ni.NLI[0],
                             A_prompt=ni.HEAD["XNLI"] + f"Premise: {r['premise']}\nHypothesis: {r['hypothesis']}",
                             hindi_reference=f"Premise: {h['premise']}\nHypothesis: {h['hypothesis']}"))
    # then XNLI contradiction (NEW-032), continuing the same generator
    left2 = [i for i in pools[2] if i not in xnli_drawn[2]]
    xnli_con = []
    for i in rng.sample(left2, N_NEXT):
        r, h = xe[i], xh[i]
        xnli_con.append(dict(dataset="XNLI", source_id=f"facebook/xnli test row {i}", gold_answer=ni.NLI[2],
                             A_prompt=ni.HEAD["XNLI"] + f"Premise: {r['premise']}\nHypothesis: {r['hypothesis']}",
                             hindi_reference=f"Premise: {h['premise']}\nHypothesis: {h['hypothesis']}"))
    # then Belebele (NEW-018), continuing the same generator: new passages, one question each, built as in source()
    bele = []
    for link in rng.sample([l for l in sorted(by_link) if l not in bele_drawn], N_NEXT):
        r = rng.choice(by_link[link])
        k, opts = key(r), [r[f"mc_answer{i}"] for i in range(1, 5)]
        bele.append(dict(dataset="Belebele", source_id=f"{link}::q{r['question_number']}",
                         gold_answer=ni.LETTERS[int(r["correct_answer_num"]) - 1],
                         A_prompt=ni.HEAD["Belebele"] + f"Passage: {r['flores_passage']}\nQuestion: {r['question']}\n"
                                  + "\n".join(f"{l}. {o}" for l, o in zip(ni.LETTERS, opts)),
                         hindi_reference=f"{hd[k]['flores_passage']}\n\nप्रश्न: {hd[k]['question']}",
                         hindi_reference_roman=f"{hl[k]['flores_passage']}\n\nPrashn: {hl[k]['question']}"))
    return xnli, mmmlu, xnli_ent, xnli_con, bele


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    xnli, mmmlu, xnli_ent, xnli_con, bele = next_picks()
    later = {0: xnli_ent, 2: xnli_con, "Belebele": bele}
    if cmd == "candidates":
        for name, lst in (("XNLI (neutral)", xnli), ("MMMLU (new subjects)", mmmlu),
                          ("XNLI (entailment, for NEW-024)", xnli_ent), ("XNLI (contradiction, for NEW-032)", xnli_con),
                          ("Belebele (new passages, for NEW-018)", bele)):
            print(f"\n##### next {name} picks, in seed-42 order")
            for n, c in enumerate(lst, 1):
                print(f"\n--- {n}. {c['source_id']}  gold {c['gold_answer']}  ({ni.words(c['A_prompt'].split(chr(10) * 2, 1)[1])} words incl. labels)"
                      f"\n{c['A_prompt']}\n--- official Hindi ---\n{c['hindi_reference']}")
        return
    if cmd == "replace-later" and len(sys.argv) == 4 and sys.argv[2] in LATER:
        item, n = sys.argv[2], int(sys.argv[3])
        mm = LATER[item][0] in ("MMMLU", "Belebele")      # MMMLU continues this morning's MMMLU list (picks 1-3 were
        new = (mmmlu if LATER[item][0] == "MMMLU" else later[LATER[item][0]])[n - 1]   # passed over or used)
        from openpyxl import load_workbook
        wb = load_workbook(ni.ITEMS)
        ws, log = wb["Items"], wb["Replacement log"]
        if any(r[0] == item for r in log.iter_rows(min_row=2, values_only=True)):
            sys.exit(f"{item} was already replaced, so nothing was changed.")
        head = [c.value for c in ws[1]]
        row = next(r for r in ws.iter_rows(min_row=2) if r[0].value == item)
        old = row[head.index("source_id")].value
        if mm:                                            # same benchmark, and a pick not already in the file
            assert row[head.index("dataset")].value == new["dataset"] == LATER[item][0]
            in_file = {r[head.index("source_id")] for r in ws.iter_rows(min_row=2, values_only=True)}
            used = {r[3] for r in log.iter_rows(min_row=2, values_only=True)} | {r[1] for r in log.iter_rows(min_row=2, values_only=True)}
            assert new["source_id"] not in in_file | used, f"{new['source_id']} is already used or passed over"
        else:
            assert row[head.index("gold_answer")].value == ni.NLI[LATER[item][0]] == new["gold_answer"]
        for c in ("english_replaced", "romanized_spans", "devanagari_spans", "B_prompt", "C_prompt", "notes"):
            row[head.index(c)].value = None               # the failed span work (kept in the generation chat)
        for c in ("dataset", "source_id", "gold_answer", "A_prompt", "hindi_reference", "hindi_reference_roman"):
            row[head.index(c)].value = new.get(c, "")
        log.append([item, old, LATER[item][1], new["source_id"],
                    f"MMMLU pick {n} in the continued seed-42 order (this morning's MMMLU list; picks 1-3 passed over or used)"
                    if LATER[item][0] == "MMMLU" else
                    f"Belebele pick {n} in the continued seed-42 order (new passages, after all earlier picks)"
                    if LATER[item][0] == "Belebele" else f"XNLI {ni.NLI[LATER[item][0]]} pick {n} in the continued seed-42 order (after this morning's picks)",
                    date.today().isoformat()])
        for sid, why in SKIPPED_LATER.get(item, {}).items():
            log.append(["(not used)", sid, why, "", f"candidate passed over for {item}", date.today().isoformat()])
        wb.save(ni.ITEMS)
        print(f"{item}: {old}  ->  {new['source_id']}  (span work cleared, logged)")
        return
    if cmd != "apply" or len(sys.argv) != 5:
        sys.exit(__doc__)
    picks = {"NEW-027": xnli[int(sys.argv[2]) - 1], "NEW-036": mmmlu[int(sys.argv[3]) - 1],
             "NEW-041": mmmlu[int(sys.argv[4]) - 1]}
    from openpyxl import load_workbook
    wb = load_workbook(ni.ITEMS)
    ws = wb["Items"]
    head = [c.value for c in ws[1]]
    if "Replacement log" in wb.sheetnames:
        sys.exit("The replacements were already applied, so nothing was changed.")
    log = wb.create_sheet("Replacement log")
    log.append(["item_id", "replaced source_id", "reason", "new source_id", "picked as", "date"])
    pos = {"NEW-027": ("XNLI", sys.argv[2]), "NEW-036": ("MMMLU", sys.argv[3]), "NEW-041": ("MMMLU", sys.argv[4])}
    for row in ws.iter_rows(min_row=2):
        item = row[0].value
        if item not in picks:
            continue
        if any(row[head.index(c)].value for c in ("romanized_spans", "B_prompt", "C_prompt")):
            sys.exit(f"{item} already has span work, so nothing was changed.")
        old, new = row[head.index("source_id")].value, picks[item]
        for c in ("dataset", "source_id", "gold_answer", "A_prompt", "hindi_reference", "hindi_reference_roman"):
            row[head.index(c)].value = new.get(c, "")
        bench, n = pos[item]
        log.append([item, old, BROKEN[item][1], new["source_id"],
                    f"{bench} pick {n} in the continued seed-42 order", date.today().isoformat()])
        print(f"{item}: {old}  ->  {new['source_id']}")
    for sid, why in SKIPPED.items():
        log.append(["(not used)", sid, why, "", "candidate passed over", date.today().isoformat()])
    for col, width in zip("ABCDEF", [10, 40, 70, 40, 50, 12]):
        log.column_dimensions[col].width = width
    wb.save(ni.ITEMS)
    print("Saved, with a 'Replacement log' sheet.")


if __name__ == "__main__":
    main()

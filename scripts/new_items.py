"""Pick, check and merge the 35 new code-mixed items (NEW-011 to NEW-045).

Run from the nlp-cl folder, one step at a time:
  python scripts/new_items.py source           pick 35 items -> data/private/new_items_35.xlsx
  python scripts/new_items.py check            CMI and span checks on the rows you have filled
  python scripts/new_items.py briefs           ready-to-paste generation briefs (--pilot: the 10 pilot items)
  python scripts/new_items.py review           next batch of reviewer files -> data/private/Review_35_R1_b1.xlsx, ..._R2_b1.xlsx
  python scripts/new_items.py merge            inclusion rule -> data/private/stimuli_45/stimuli.csv
  python scripts/new_items.py prereview        (preliminary) all checked items, before review -> data/private/stimuli_45_prereview/stimuli.csv
"""
import csv
import random
import re
import sys
import unicodedata
from pathlib import Path

PRIV = Path("data/private")
ITEMS = PRIV / "new_items_35.xlsx"
REV_MERGED = PRIV / "Review_35_merged.xlsx"
MASTER = PRIV / "Hinglish_Tokenizer_Evaluation.xlsx"
PILOT = Path("outputs/2026-11-06-study-workbooks/Generator_Review_Pilot.xlsx")
STIM10 = PRIV / "stimuli.csv"
STIM45 = PRIV / "stimuli_45" / "stimuli.csv"
STIM45_PRE = PRIV / "stimuli_45_prereview" / "stimuli.csv"   # before human review (preliminary only)
LETTERS, NLI = ["A", "B", "C", "D"], ["entailment", "neutral", "contradiction"]
HEAD = {
    "Belebele": "Read the passage and answer the question. Return only A, B, C, or D.\n\n",
    "XNLI": ("Determine whether the hypothesis is entailed by, neutral with respect to, or contradicts "
             "the premise.\nReturn only entailment, neutral, or contradiction.\n\n"),
    "MMMLU": "Answer the multiple-choice question. Return only A, B, C, or D.\n\n",
}
# The switchable fields; CMI is counted over exactly these (matches Human Review W/X for the 10 pilot items)
FIELD_RE = {"Belebele": r"Passage: (.*?)\nQuestion: (.*?)\nA\. ",
            "XNLI": r"Premise: (.*?)\nHypothesis: (.*)$",
            "MMMLU": r"Question: (.*?)\nA\. "}
COLS = ["item_id", "dataset", "source_id", "gold_answer", "A_prompt", "hindi_reference",
        "hindi_reference_roman", "english_replaced", "romanized_spans", "devanagari_spans",
        "B_prompt", "C_prompt", "notes"]
SCORES = ["meaning", "answer", "naturalness", "script quality"]
REV_COLS = ["Candidate ID", "Item ID", "Benchmark", "Condition", "Gold answer",
            "English baseline prompt (A)", "Candidate prompt (paste full B/C here)",
            "Hindi span(s) to preserve"]
for _k in (1, 2):
    REV_COLS += [f"R{_k} {s} (1-5)" for s in SCORES] + [f"R{_k} notes"]
STIM_COLS = ["prompt_id", "item_id", "dataset", "condition", "prompt_text", "gold_answer",
             "romanized_hindi_spans", "devanagari_hindi_spans"]
STRIP = ".,;:!?\"'()[]{}“”‘’-–—।"


def clean(text):
    text = unicodedata.normalize("NFC", str(text or "")).replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip() for line in text.strip().split("\n"))


def words(text):
    """CMI word count: whitespace tokens, edge punctuation stripped, tokens with numerals dropped."""
    n = 0
    for w in str(text or "").split():
        w = w.strip(STRIP)
        if w and not any(ch.isdigit() for ch in w):
            n += 1
    return n


def parts(cell):
    return [s.strip() for s in str(cell or "").split("|") if s.strip()]


def fields(ds, prompt):
    m = re.search(FIELD_RE[ds], clean(prompt), re.S)
    return list(m.groups()) if m else None


def frame(ds, prompt):
    """The prompt with the switchable fields blanked out: must be identical in A, B and C."""
    p = clean(prompt)
    m = re.search(FIELD_RE[ds], p, re.S)
    if not m:
        return None
    out, last = [], 0
    for i in range(1, len(m.groups()) + 1):
        out += [p[last:m.start(i)], "<F>"]
        last = m.end(i)
    return "".join(out) + p[last:]


def cmi(en, hi):
    return round(1 - max(en, hi) / (en + hi), 6) if en + hi else 0.0


def in_gate(c):
    return 0.28 <= c <= 0.32


def check_row(r):
    """Return (stage, problems). Stages: needs spans / ready to generate / ready for review / fix."""
    ds, a = r["dataset"], clean(r["A_prompt"])
    ro, de, en = parts(r["romanized_spans"]), parts(r["devanagari_spans"]), parts(r["english_replaced"])
    if not (ro or de or en):
        return "needs spans", []
    probs = []
    x = sum(words(s) for s in ro)
    if len(ro) != len(de) or sum(words(s) for s in de) != x:
        probs.append(f"{len(ro)} Romanized spans ({x} words) vs {len(de)} Devanagari spans "
                     f"({sum(words(s) for s in de)} words): they must match one-to-one, in the same order")
    if not (r["B_prompt"] or r["C_prompt"]):        # before generation: check the plan
        if len(en) != len(ro):
            probs.append(f"{len(en)} English phrases for {len(ro)} spans: list the English each span replaces")
        fa = " ".join(fields(ds, a) or [])
        probs += [f"English phrase not found word-for-word in the switchable text: {e!r}" for e in en if e not in fa]
        w = words(fa) - sum(words(e) for e in en)
        if not in_gate(cmi(w, x)):
            probs.append(f"planned CMI {cmi(w, x):.3f} (English {w}, Hindi {x}) is outside 0.28-0.32: aim for "
                         f"about {round(0.3 * (w + x))} Hindi words out of {w + x}")
        return ("fix" if probs else "ready to generate"), probs
    for cond, text, sp in (("B", r["B_prompt"], ro), ("C", r["C_prompt"], de)):   # after: check the real text
        text = clean(text)
        if not text:
            probs.append(f"{cond}_prompt is empty")
            continue
        if frame(ds, text) != frame(ds, a):
            probs.append(f"{cond}: text outside the switched part differs from A "
                         "(instructions, labels and answer options must be copied exactly)")
        missing = [s for s in sp if s not in text]
        if missing:
            probs.append(f"{cond}: spans not found word-for-word (the tokenizer script needs exact spans): {missing}")
        f = fields(ds, text)
        if f:
            xs = sum(words(s) for s in sp)
            ws = sum(words(t) for t in f) - xs
            if not in_gate(cmi(ws, xs)):
                probs.append(f"{cond}: actual CMI {cmi(ws, xs):.3f} (English {ws}, Hindi {xs}) is outside 0.28-0.32")
    return ("fix" if probs else "ready for review"), probs


# Word-order rule (Equivalence Constraint): Hindi is verb-final, so English words that belong to a
# Hindi verb must not follow it ("shikayat karta hai about ..."). Flags a span that ends in a Hindi
# verb and is followed directly by an English word that is not a clause-joining word.
HI_VERB_END = set("""hai hain tha thi the ho hoga hogi honge hota hoti hote raha rahi rahe gaya gayi gaye gai
    karta karti karte kiya kiye kie sakta sakti sakte jata jati jate jaata jaati jaate deta deti dete
    leta leti lete chahiye lagta lagti lagte milta milti milte""".split()) | set(
    """है हैं था थी थे हो होगा होगी होंगे होता होती होते रहा रही रहे गया गई गए गयी गये करता करती करते
    किया किए किये सकता सकती सकते जाता जाती जाते देता देती देते लेता लेती लेते चाहिए लगता लगती लगते
    मिलता मिलती मिलते""".split())
JOINERS = set("and but or so because while whereas when if although though since unless until "
              "that which who where then yet".split())


def word_order_warnings(r):
    out = []
    pairs = [(clean(r["B_prompt"]), parts(r["romanized_spans"])), (clean(r["C_prompt"]), parts(r["devanagari_spans"]))]
    for text, spans in pairs[:1] if pairs[0][0] else pairs[1:]:   # B and C share switch points: check B, else C
        for sp in spans:
            last = sp.split()[-1].strip(STRIP).lower() if sp.split() else ""
            if last not in HI_VERB_END:
                continue
            i = text.find(sp)
            while i != -1:
                rest = text[i + len(sp):]
                m = re.match(r"[ \t]+([A-Za-z][A-Za-z'-]*)", rest)
                if m and m.group(1).lower() not in JOINERS and not any(rest.lstrip().startswith(o) for o in spans):
                    nxt = " ".join(rest.split()[:3])
                    out.append(f"word order: '...{' '.join(sp.split()[-2:])} {nxt}...': English words that belong "
                               "to the Hindi verb come after it; put them inside the Hindi phrase or switch a different phrase")
                i = text.find(sp, i + 1)
    return list(dict.fromkeys(out))


def read_items():
    from openpyxl import load_workbook
    ws = load_workbook(ITEMS, read_only=True, data_only=True)["Items"]
    rows = list(ws.iter_rows(values_only=True))
    head = [str(h or "").strip() for h in rows[0]]
    out = []
    for row in rows[1:]:
        r = {h: ("" if v is None else str(v)) for h, v in zip(head, row)}
        if r.get("item_id"):
            for k in ("A_prompt", "B_prompt", "C_prompt"):
                r[k] = clean(r.get(k, ""))
            out.append(r)
    return out


def source():
    if ITEMS.exists():
        sys.exit(f"{ITEMS} already exists, so nothing was changed (it may hold your span work).")
    from datasets import load_dataset
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Alignment
    rng = random.Random(42)
    master = load_workbook(MASTER, read_only=True)
    used = " ".join(str(r[5] or "") for r in master["Prompt Tracker"].iter_rows(min_row=2, values_only=True))
    used_ids = " ".join(str(r[2] or "") for r in master["Human Review"].iter_rows(min_row=2, values_only=True))
    rows = []

    # Belebele: 11 new passages (one question each), with the official Hindi and Romanized Hindi versions
    en, hd, hl = (load_dataset("facebook/belebele", c, split="test") for c in ("eng_Latn", "hin_Deva", "hin_Latn"))
    key = lambda r: (r["link"], r["question_number"])
    hd, hl = {key(r): r for r in hd}, {key(r): r for r in hl}
    by_link = {}
    for r in en:
        if (r["link"] not in used_ids and key(r) in hd and key(r) in hl
                and words(r["flores_passage"]) + words(r["question"]) <= 120):
            by_link.setdefault(r["link"], []).append(r)
    for link in rng.sample(sorted(by_link), 11):
        r = rng.choice(by_link[link])
        k, opts = key(r), [r[f"mc_answer{i}"] for i in range(1, 5)]
        rows.append(dict(
            dataset="Belebele", source_id=f"{link}::q{r['question_number']}",
            gold_answer=LETTERS[int(r["correct_answer_num"]) - 1],
            A_prompt=HEAD["Belebele"] + f"Passage: {r['flores_passage']}\nQuestion: {r['question']}\n"
                     + "\n".join(f"{l}. {o}" for l, o in zip(LETTERS, opts)),
            hindi_reference=f"{hd[k]['flores_passage']}\n\nप्रश्न: {hd[k]['question']}",
            hindi_reference_roman=f"{hl[k]['flores_passage']}\n\nPrashn: {hl[k]['question']}"))

    # XNLI: 12 pairs, 4 per label, with the official Hindi translation
    xe = load_dataset("facebook/xnli", "en", split="test")
    xh = load_dataset("facebook/xnli", "hi", split="test")
    pools, hi_labels = {0: [], 1: [], 2: []}, xh["label"]
    for i, r in enumerate(xe):
        if (8 <= words(r["premise"]) + words(r["hypothesis"]) <= 40 and r["premise"] not in used
                and hi_labels[i] == r["label"]):
            pools[r["label"]].append(i)
    for lab in (0, 1, 2):
        for i in rng.sample(pools[lab], 4):
            r, h = xe[i], xh[i]
            rows.append(dict(
                dataset="XNLI", source_id=f"facebook/xnli test row {i}", gold_answer=NLI[lab],
                A_prompt=HEAD["XNLI"] + f"Premise: {r['premise']}\nHypothesis: {r['hypothesis']}",
                hindi_reference=f"Premise: {h['premise']}\nHypothesis: {h['hypothesis']}"))

    # MMMLU: 12 questions from 12 subjects; English from MMLU, Hindi from OpenAI's professional translation.
    # Rows are paired by subject and position, and kept only if the answer keys agree.
    me = load_dataset("cais/mmlu", "all", split="test")
    mh = load_dataset("openai/MMMLU", "HI_IN", split="test")
    if not {"Question", "A", "B", "C", "D", "Answer", "Subject"} <= set(mh.column_names):
        sys.exit(f"MMMLU columns are {mh.column_names}. Copy this message to Claude.")
    en_by, hi_by, cands = {}, {}, {}
    for r in me:
        en_by.setdefault(r["subject"], []).append(r)
    for r in mh:
        hi_by.setdefault(r["Subject"], []).append(r)
    for s, lst in en_by.items():
        if len(hi_by.get(s, [])) != len(lst):
            continue
        for k, (r, h) in enumerate(zip(lst, hi_by[s])):
            if (LETTERS[int(r["answer"])] == str(h["Answer"]).strip() and 8 <= words(r["question"]) <= 45
                    and r["question"] not in used):
                cands.setdefault(s, []).append((k, r, h))
    if len(cands) < 12:
        sys.exit(f"MMMLU pairing found only {len(cands)} usable subjects. Copy this message to Claude.")
    for s in rng.sample(sorted(cands), 12):
        k, r, h = rng.choice(cands[s])
        rows.append(dict(
            dataset="MMMLU", source_id=f"{s}::{k}", gold_answer=LETTERS[int(r["answer"])],
            A_prompt=HEAD["MMMLU"] + f"Question: {r['question']}\n"
                     + "\n".join(f"{l}. {o}" for l, o in zip(LETTERS, r["choices"])),
            hindi_reference=f"प्रश्न: {h['Question']}\n" + "\n".join(f"{l}. {h[l]}" for l in LETTERS)))

    wb = Workbook()
    ws = wb.active
    ws.title = "Items"
    ws.append(COLS)
    for n, r in enumerate(rows, start=11):
        r["item_id"] = f"NEW-{n:03d}"
        ws.append([r.get(c, "") for c in COLS])
    for col, width in zip("ABCDEFGHIJKLM", [10, 10, 24, 8, 70, 70, 45, 40, 40, 40, 70, 70, 30]):
        ws.column_dimensions[col].width = width
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "B2"
    ITEMS.parent.mkdir(parents=True, exist_ok=True)
    wb.save(ITEMS)
    print(f"Wrote {len(rows)} items to {ITEMS}: "
          + ", ".join(f"{d} {sum(r['dataset'] == d for r in rows)}" for d in HEAD))


def check():
    counts, n_warn = {}, 0
    for r in read_items():
        stage, probs = check_row(r)
        counts[stage] = counts.get(stage, 0) + 1
        if stage != "needs spans":
            print(f"{r['item_id']} ({r['dataset']}): {stage.upper()}")
            for p in probs:
                print("    -", p)
            warns = word_order_warnings(r) if (r["B_prompt"] or r["C_prompt"]) else []
            for w in warns:
                print("    ! check", w)
            n_warn += bool(warns)
    print("\nSummary:", ", ".join(f"{k}: {v}" for k, v in counts.items()))
    if n_warn:
        print(f"{n_warn} item(s) have a word-order warning (!): fix them before review unless the sentence "
              "clearly reads naturally. Warnings do not block review.")


def briefs(pilot):
    from openpyxl import load_workbook
    brief = load_workbook(PILOT)["Generation Prompt"]["B3"].value
    slots = ["[PASTE FULL A PROMPT]", "[PASTE ALIGNED ROMANIZED SPANS]",
             "[PASTE ALIGNED DEVANAGARI SPANS]", "[PASTE GOLD ANSWER]"]
    if not all(s in brief for s in slots):
        sys.exit("The brief in Generation Prompt!B3 has changed; fill it by hand.")
    todo = []
    if pilot:
        rows = list(load_workbook(MASTER, read_only=True)["Prompt Tracker"].iter_rows(min_row=2, values_only=True))
        by = {str(r[0]): r for r in rows if r[0]}
        for pid, r in by.items():
            item = pid[:-2]
            if pid.endswith("-A") and r[5] and not item.startswith("NEW"):
                todo.append((item, r[5], by[item + "-B"][7], by[item + "-C"][8], r[6]))
    else:
        for r in read_items():
            if check_row(r)[0] == "ready to generate":
                todo.append((r["item_id"], r["A_prompt"], r["romanized_spans"], r["devanagari_spans"], r["gold_answer"]))
    out = PRIV / "briefs"
    out.mkdir(parents=True, exist_ok=True)
    for item, a, ro, de, gold in todo:
        text = brief
        for slot, val in zip(slots, (a, ro, de, gold)):
            text = text.replace(slot, str(val or ""))
        (out / f"{item}.txt").write_text(text, encoding="utf-8")
    print(f"Wrote {len(todo)} briefs to {out}")


def batches(k):
    """Reviewer k's files, one per batch: Review_35_R1_b1.xlsx, Review_35_R1_b2.xlsx, ..."""
    return sorted(PRIV.glob(f"Review_35_R{k}_b*.xlsx"))


def read_review(path):
    from openpyxl import load_workbook
    rows = list(load_workbook(path, read_only=True, data_only=True)["Review Packet"].iter_rows(values_only=True))
    head = [str(h or "").strip() for h in rows[0]]
    return {str(r[0]): dict(zip(head, r)) for r in rows[1:] if r[0]}


def review():
    """Make the next batch of reviewer files with every item that is ready and not sent before."""
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Alignment
    sent = set()
    for p in batches(1):
        sent |= set(read_review(p))
    ready = [r for r in read_items()
             if check_row(r)[0] == "ready for review" and f"{r['item_id']}-B" not in sent]
    if not ready:
        sys.exit("No new items are READY FOR REVIEW (run check).")
    n = len(batches(1)) + 1
    paths = [PRIV / f"Review_35_R{k}_b{n}.xlsx" for k in (1, 2)]
    scales = load_workbook(PILOT)["Instructions"]
    for path in paths:
        wb = Workbook()
        ws = wb.active
        ws.title = "Review Packet"
        ws.append(REV_COLS)
        for r in ready:
            for cond, text, sp in (("B", r["B_prompt"], r["romanized_spans"]), ("C", r["C_prompt"], r["devanagari_spans"])):
                ws.append([f"{r['item_id']}-{cond}", r["item_id"], r["dataset"], cond, r["gold_answer"],
                           r["A_prompt"], text, sp])
        for col, width in zip("ABCDEFGH", [12, 10, 10, 9, 8, 60, 60, 40]):
            ws.column_dimensions[col].width = width
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "I2"
        sc = wb.create_sheet("Scales")
        for i in range(5, 9):
            sc.append([scales.cell(i, 1).value, scales.cell(i, 2).value])
        wb.save(path)
    print(f"Batch {n}: {len(ready)} items ({2 * len(ready)} rows) -> {paths[0]} and {paths[1]}")


def merge():
    from openpyxl import Workbook

    def num(v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    r1, r2 = {}, {}
    for k, rev in ((1, r1), (2, r2)):
        for p in batches(k):
            rev.update(read_review(p))
    included, scored = [], []
    for r in read_items():
        item = r["item_id"]
        stage, probs = check_row(r)
        if stage != "ready for review":
            print(f"{item}: skipped ({stage}) {'; '.join(probs)}")
            continue
        vals = {}
        for cond in "BC":
            cid = f"{item}-{cond}"
            for k, rev in ((1, r1), (2, r2)):
                for s in SCORES:
                    vals[(cond, k, s)] = num(rev.get(cid, {}).get(f"R{k} {s} (1-5)"))
        if any(v is None for v in vals.values()):
            print(f"{item}: not fully reviewed yet, left out")
            continue
        for cond in "BC":
            cid = f"{item}-{cond}"
            scored.append([cid, item, r["dataset"], cond, r["gold_answer"], r["A_prompt"],
                           r[f"{cond}_prompt"], r["romanized_spans" if cond == "B" else "devanagari_spans"]]
                          + [vals[(cond, 1, s)] for s in SCORES] + [r1[cid].get("R1 notes")]
                          + [vals[(cond, 2, s)] for s in SCORES] + [r2[cid].get("R2 notes")])
        low = min(v for (c, k, s), v in vals.items() if s in ("meaning", "answer"))
        if low < 4:
            print(f"{item}: EXCLUDED (lowest meaning/answer score {low:g}; fix and re-review over the winter)")
            continue
        included.append(r)
    wb = Workbook()
    ws = wb.active
    ws.title = "Review Packet"
    ws.append(REV_COLS)
    for row in scored:
        ws.append(row)
    wb.save(REV_MERGED)
    write_stimuli(included, STIM45)
    print(f"Both reviewers' scores for the new items are in {REV_MERGED} (for agreement.py).")


def write_stimuli(included, path):
    """The 10 pilot items (stimuli.csv) plus the given new items, as condition-level prompts A, B, C."""
    base = []
    if STIM10.exists():
        with STIM10.open(encoding="utf-8-sig", newline="") as f:
            base = list(csv.DictReader(f))
    else:
        print(f"WARNING: {STIM10} not found (run the 3d export first); writing only the new items")
    out = list(base)
    for r in included:
        for cond, text, ro, de in (("A", r["A_prompt"], "", ""),
                                   ("B", r["B_prompt"], " | ".join(parts(r["romanized_spans"])), ""),
                                   ("C", r["C_prompt"], "", " | ".join(parts(r["devanagari_spans"])))):
            out.append(dict(prompt_id=f"{r['item_id']}-{cond}", item_id=r["item_id"], dataset=r["dataset"],
                            condition=cond, prompt_text=text, gold_answer=r["gold_answer"],
                            romanized_hindi_spans=ro, devanagari_hindi_spans=de))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=STIM_COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    n_items = len({r["item_id"] for r in out})
    print(f"\nIncluded {len(included)} new items. {path} has {n_items} items ({len(out)} prompts).")


def prereview():
    """BEFORE human review: all new items that pass the automated check -> stimuli_45_prereview/stimuli.csv.
    For preliminary tokenizer results only (12 Dec 2026 presentation); the reviewed set comes from merge."""
    included = []
    for r in read_items():
        stage, probs = check_row(r)
        if stage != "ready for review":
            print(f"{r['item_id']}: skipped ({stage}) {'; '.join(probs)}")
            continue
        included.append(r)
    write_stimuli(included, STIM45_PRE)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cmds = {"source": source, "check": check, "review": review, "merge": merge, "prereview": prereview,
            "briefs": lambda: briefs("--pilot" in sys.argv)}
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd not in cmds:
        sys.exit(__doc__)
    cmds[cmd]()

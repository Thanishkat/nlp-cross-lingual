"""Experiment 1 + 1b: token tax across Indian languages/scripts, and vocabulary coverage."""
import collections
import pandas as pd
import tiktoken
from datasets import load_dataset
from transformers import AutoTokenizer

LANGS = ["eng_Latn", "hin_Latn", "hin_Deva", "mar_Deva", "npi_Latn", "npi_Deva",
         "ben_Latn", "ben_Beng", "urd_Latn", "urd_Arab", "guj_Gujr", "pan_Guru",
         "tel_Telu", "tam_Taml", "kan_Knda", "mal_Mlym"]          # English must stay first
TOKENIZERS = {
    "Llama-3.1-8B": "unsloth/Llama-3.1-8B-Instruct",
    "Qwen3-8B": "Qwen/Qwen3-8B",
    "Gemma-3-4B": "unsloth/gemma-3-4b-it",
    "Mistral-7B-v0.3": "mistralai/Mistral-7B-Instruct-v0.3",
    "Sarvam-1": "sarvamai/sarvam-1",
    "Sarvam-M": "sarvamai/sarvam-m",
    "DeepSeek-V3": "deepseek-ai/DeepSeek-V3",
    "Krutrim-2": "krutrim-ai-labs/Krutrim-2-instruct",
    "GPT-4o (o200k)": "tiktoken",
}
SCRIPTS = {"Devanagari": (0x0900, 0x097F), "Bengali": (0x0980, 0x09FF),
           "Gurmukhi": (0x0A00, 0x0A7F), "Gujarati": (0x0A80, 0x0AFF),
           "Tamil": (0x0B80, 0x0BFF), "Telugu": (0x0C00, 0x0C7F),
           "Kannada": (0x0C80, 0x0CFF), "Malayalam": (0x0D00, 0x0D7F),
           "Arabic/Urdu": (0x0600, 0x06FF)}

# The same questions in every language, matched by (link, question_number)
data = {}
for lang in LANGS:
    ds = load_dataset("facebook/belebele", lang, split="test")
    data[lang] = {(r["link"], r["question_number"]): r["flores_passage"] + "\n" + r["question"]
                  for r in ds}
keys = sorted(set.intersection(*(set(d) for d in data.values())))
print("matched questions:", len(keys))

def load(repo):
    if repo == "tiktoken":
        enc = tiktoken.get_encoding("o200k_base")
        def piece(i):
            try:
                return enc.decode_single_token_bytes(i).decode("utf-8", errors="replace")
            except KeyError:
                return ""
        return enc.encode, piece, enc.n_vocab
    tok = AutoTokenizer.from_pretrained(repo)
    return (lambda t: tok.encode(t, add_special_tokens=False)), (lambda i: tok.decode([i])), len(tok)

rows, vocab_rows = [], []
for name, repo in TOKENIZERS.items():
    try:
        encode, piece, n_vocab = load(repo)
    except Exception as e:
        print("SKIPPED", name, "->", e)
        continue
    partial = {}
    def is_partial(i):                      # token that is not even one whole character
        if i not in partial:
            partial[i] = "�" in piece(i)
        return partial[i]
    for lang in LANGS:
        n_tok = n_chars = n_words = n_part = 0
        for k in keys:
            text = data[lang][k]
            ids = encode(text)
            n_tok += len(ids); n_chars += len(text); n_words += len(text.split())
            n_part += sum(is_partial(i) for i in ids)
        if lang == "eng_Latn":
            eng_tokens = n_tok
        rows.append(dict(tokenizer=name, lang=lang, tokens=n_tok,
                         tax_vs_english=round(n_tok / eng_tokens, 3),
                         tokens_per_word=round(n_tok / n_words, 3),
                         chars_per_token=round(n_chars / n_tok, 3),
                         pct_partial_char_tokens=round(100 * n_part / n_tok, 2)))
    counts = collections.Counter()           # 1b: vocabulary entries per script
    for i in range(n_vocab):
        p = piece(i)
        if "�" in p:
            continue
        for s, (lo, hi) in SCRIPTS.items():
            if any(lo <= ord(ch) <= hi for ch in p):
                counts[s] += 1
    vocab_rows.append(dict(tokenizer=name, vocab_size=n_vocab, **counts))
    print("done", name)

tax = pd.DataFrame(rows)
tax.to_csv("results/exp1_token_tax.csv", index=False)
pd.DataFrame(vocab_rows).fillna(0).to_csv("results/exp1b_vocab_coverage.csv", index=False)
print(tax.pivot(index="lang", columns="tokenizer", values="tax_vs_english").round(2))

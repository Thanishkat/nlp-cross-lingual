"""Unit tests that need no model downloads.

Run from the repository root:
    python -m unittest discover -s tests -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from crosslingual.scoring import score_output  # noqa: E402
from crosslingual.tokenization import find_span_offsets, find_words, measure_prompt  # noqa: E402


class CharTokenizer:
    """Fake fast tokenizer: one token per non-space character, with offsets."""

    name_or_path = "fake/char-tokenizer"

    def __call__(self, text, **kwargs):
        offsets = [(i, i + 1) for i, ch in enumerate(text) if not ch.isspace()]
        return {
            "input_ids": list(range(len(offsets))),
            "offset_mapping": offsets,
            "special_tokens_mask": [0] * len(offsets),
        }


class WordCountingTests(unittest.TestCase):
    def test_devanagari_words_are_not_split_at_vowel_signs(self):
        for word in ["हिंदी", "किताब", "प्रश्न", "क्या"]:
            with self.subTest(word=word):
                self.assertEqual([m.group(0) for m in find_words(word)], [word])

    def test_devanagari_sentence_word_count(self):
        self.assertEqual(len(find_words("यह किताब बहुत अच्छी है")), 5)

    def test_romanized_and_english_words(self):
        self.assertEqual([m.group(0) for m in find_words("yeh kitaab don't work")],
                         ["yeh", "kitaab", "don't", "work"])

    def test_repeated_spans_are_found_in_order(self):
        text = "kitaab aur kitaab"
        self.assertEqual(find_span_offsets(text, ["kitaab", "kitaab"]), [(0, 6), (11, 17)])


class MeasurePromptTests(unittest.TestCase):
    def test_devanagari_fertility_uses_whole_words(self):
        row = {
            "prompt_id": "p1", "item_id": "i1", "condition": "C",
            "prompt_text": "Read this: किताब",
            "devanagari_hindi_spans": "किताब",
        }
        result = measure_prompt(CharTokenizer(), row, tokenizer_revision="test")
        self.assertEqual(result["hindi_span_word_count"], 1)
        self.assertEqual(result["hindi_span_token_count"], 5)  # 5 code points
        self.assertAlmostEqual(result["hindi_token_fertility"], 5.0)
        self.assertEqual(result["hindi_single_token_retention"], 0.0)

    def test_chat_count_when_template_returns_a_dict(self):
        class DictChatTokenizer(CharTokenizer):   # transformers 5: apply_chat_template returns a BatchEncoding
            def apply_chat_template(self, messages, **kwargs):
                ids = list(range(7))
                return {"input_ids": ids, "attention_mask": [1] * len(ids)}

        row = {"prompt_id": "p1", "item_id": "i1", "condition": "A", "prompt_text": "Read this"}
        result = measure_prompt(DictChatTokenizer(), row, tokenizer_revision="test")
        self.assertEqual(result["chat_input_token_count"], 7)    # not 2, the number of dict keys
        self.assertEqual(result["chat_template_status"], "applied")


class ScoringTests(unittest.TestCase):
    def test_multiple_choice(self):
        self.assertEqual(score_output("B", "b"), ("b", True))
        self.assertEqual(score_output("Answer: (C)", "a"), ("c", False))
        self.assertEqual(score_output("The answer is D", "d"), ("d", True))

    def test_answer_in_brackets_followed_by_reasoning(self):
        self.assertEqual(score_output("Answer: (B) because the passage says so", "b"), ("b", True))
        self.assertEqual(score_output("Answer: Because the passage says so", "b"), (None, None))

    def test_unparseable_answer_stays_missing(self):
        self.assertEqual(score_output("I think it might be Paris", "a"), (None, None))

    def test_xnli_numeric_labels_map_to_names(self):
        self.assertEqual(score_output("2", "contradiction"), ("contradiction", True))


if __name__ == "__main__":
    unittest.main()

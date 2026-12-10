"""CPU tests for data integrity and assistant-label masking; no torch required."""
import csv
import hashlib
import json
import unittest

from app.tutor import reference_json
from training.prepare_data import ROOT, EXCLUDED, prepare
from training.train_lora import encode_record


class CharacterTokenizer:
    def apply_chat_template(self, messages, tokenize, add_generation_prompt, enable_thinking):
        text = "".join(f"<{m['role']}>{m['content']}!" for m in messages)
        return text + ("<assistant>" if add_generation_prompt else "")

    def __call__(self, text, add_special_tokens):
        return {"input_ids": [ord(c) for c in text]}


class PipelineTests(unittest.TestCase):
    def test_absolute_value_bars_are_not_hint_delimiters(self):
        result = json.loads(reference_json({"ref_diagnosis": "d", "ref_check": "c",
                                            "ref_hints": "Use |z| here | Then check |z| again"}))
        self.assertEqual(result["hint_steps"], ["Use |z| here", "Then check |z| again"])

    def test_only_assistant_tokens_receive_labels(self):
        record = {"id": "test", "messages": [{"role": "user", "content": "prompt"},
                                              {"role": "assistant", "content": "answer"}]}
        encoded = encode_record(CharacterTokenizer(), record, 100)
        labels = encoded["labels"]
        self.assertEqual([x for x in labels if x != -100], list(map(ord, "answer!")))
        with self.assertRaisesRegex(ValueError, "No silent truncation"):
            encode_record(CharacterTokenizer(), record, 3)

    def test_split_and_original_data(self):
        original = ROOT / "data/train.csv"
        digest = hashlib.sha256(original.read_bytes()).hexdigest()
        prepare()
        splits = {s: [json.loads(line) for line in (ROOT / f"training/prepared/{s}.jsonl").read_text(encoding="utf-8").splitlines()]
                  for s in ("train", "validation")}
        self.assertEqual(sum(map(len, splits.values())), 1998)
        self.assertFalse({r["group"] for r in splits["train"]} & {r["group"] for r in splits["validation"]})
        ids = [r["id"] for records in splits.values() for r in records]
        self.assertEqual(len(set(ids)), 1998)
        self.assertFalse(set(ids) & EXCLUDED.keys())
        self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(), digest)
        hashes = {s: hashlib.sha256((ROOT / f"training/prepared/{s}.jsonl").read_bytes()).hexdigest() for s in splits}
        prepare()
        self.assertEqual(hashes, {s: hashlib.sha256((ROOT / f"training/prepared/{s}.jsonl").read_bytes()).hexdigest() for s in splits})


if __name__ == "__main__":
    unittest.main()

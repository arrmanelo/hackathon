"""Build SFT data from train.csv only; preserve the organizer's raw files."""
import csv
import hashlib
import json
from pathlib import Path

from app.tutor import build_messages, reference_json

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {"1257": "Inconsistent chemistry hint", "1733": "Contradictory check question"}


def task_group(row):
    # Keep identical tasks with different student answers in the same split.
    text = " ".join(row["task"].casefold().split())
    return hashlib.sha256((row["subject"] + "\n" + text).encode()).hexdigest()


def prepare(paired=False):
    source = ROOT / "data/train.csv"
    with source.open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    output = ROOT / "training/prepared"
    output.mkdir(parents=True, exist_ok=True)
    splits = {"train": [], "validation": []}
    for row in rows:
        if row["id"] in EXCLUDED:
            continue
        target = reference_json(row)
        assert 2 <= len(json.loads(target)["hint_steps"]) <= 4, row["id"]
        group = task_group(row)
        split = "validation" if int(group[:8], 16) % 10 == 0 else "train"
        splits[split].append({"id": row["id"], "group": group,
                              "messages": build_messages(row, []) + [
                                  {"role": "assistant", "content": target}]})
    if paired:
        from training.paired_steps import records
        extra = list(records())
        splits["train"].extend(extra)
    assert not ({r["group"] for r in splits["train"]} &
                {r["group"] for r in splits["validation"]})
    assert all(splits.values())
    for name, records in splits.items():
        (output / (name + ".jsonl")).write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
    manifest = {"source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "excluded": EXCLUDED, "counts": {k: len(v) for k, v in splits.items()},
                "split": "SHA256(subject + normalized task) modulo 10; bucket 0 is validation",
                "official_check_used_for_training": False}
    if paired:
        manifest["synthetic_training_rows"] = len(extra)
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--paired", action="store_true")
    prepare(parser.parse_args().paired)

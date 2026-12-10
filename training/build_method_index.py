"""Build from public train.csv only, using the same exclusion and validation split as LoRA."""
import collections
import csv
import json
from pathlib import Path

from app.retrieval import features
from app.tutor import reference_json
from training.prepare_data import EXCLUDED, task_group


def invariant(rows, key):
    values = {r[key] for r in rows}
    return values.pop() if len(rows) >= 3 and len(values) == 1 else ""


def build(source, destination):
    groups = collections.defaultdict(list)
    with source.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row["id"] not in EXCLUDED and int(task_group(row)[:8],16)%10:
                groups[row["subject"],row["language"],row["topic"]].append(row)
    cards = []
    for (subject, language, topic), rows in sorted(groups.items()):
        counts = collections.Counter(w for r in rows for w in features(r["task"]))
        signature = sorted(w for w,n in counts.items() if n >= len(rows)*.65)
        wrong = [r for r in rows if r["is_correct"]=="false"]
        right = [r for r in rows if r["is_correct"]=="true"]
        sequences = [json.loads(reference_json(r))["hint_steps"] for r in wrong]
        hints = [s for s in sequences[0] if all(s in h for h in sequences)] if len(sequences)>=3 else []
        question = invariant(wrong,"ref_check") or invariant(right,"ref_check")
        cards.append(dict(topic=topic,language=language,subject=subject,signature=signature,
                          hints=hints,question=question,right=invariant(right,"ref_diagnosis"),
                          wrong=invariant(wrong,"ref_diagnosis")))
    destination.write_text(json.dumps(cards,ensure_ascii=False,indent=1),encoding="utf8")


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    build(root/"data/train.csv",root/"app/method-index.json")

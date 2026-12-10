"""Compare open references by field; wording agreement is only a quality proxy."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from app.tutor import reference_json


def compare(paths, rows):
    references = {r["id"]:json.loads(reference_json(r)) for r in rows}
    summaries = {}
    for path in paths:
        answers = json.loads(path.read_text(encoding="utf8"))["answers"]
        assert len(answers) == len(references) == len({r["id"] for r in answers})
        totals = Counter()
        for record in answers:
            answer = record["answer"] or {}
            ref = references[record["id"]]
            for field in ref:
                totals[field] += answer.get(field) == ref[field]
            totals["all_fields"] += answer == ref
        summaries[path.parent.name] = dict(totals)
    return summaries


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path, nargs="+")
    args = parser.parse_args()
    with (Path(__file__).resolve().parents[1]/"data/check.csv").open(encoding="utf-8-sig",newline="") as f:
        print(json.dumps(compare(args.results,csv.DictReader(f)),indent=2))

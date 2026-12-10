"""Retrieve one recurring method hint from the training partition."""
from collections import Counter, defaultdict
import csv
from functools import lru_cache
from pathlib import Path
import re
import hashlib
from math import sqrt
from app.leak import leaks_answer, is_same_answer


def words(text):
    return frozenset(re.findall(r"[^\W\d_]{2,}", text.casefold()))


@lru_cache(maxsize=1)
def index():
    groups = defaultdict(dict)
    hints = defaultdict(Counter)
    with (Path(__file__).resolve().parents[1] / "data/train.csv").open(encoding="utf-8-sig") as stream:
        for r in csv.DictReader(stream):
            key = (r["subject"], r["language"])
            group = hashlib.sha256((r["subject"]+"\n"+" ".join(r["task"].casefold().split())).encode()).hexdigest()
            if int(group[:8],16) % 10 == 0 or r["id"] in {"1257","1733"}:
                continue
            # The search uses the maximum similarity per topic. Repeated forms
            # contribute once there, while every row still votes for its hint.
            groups[key][words(r["task"]), r["topic"]] = None
            hint = re.split(r"\s+\|\s+",r["ref_hints"])[0].strip()
            hints[key,r["topic"],r["is_correct"]][hint] += 1
    return {key: tuple(forms) for key, forms in groups.items()}, hints


def method_hint(row):
    groups,hints = index()
    key = row["subject"],row["language"]
    tokens = words(row["task"])
    scores = Counter()
    for other,topic in groups.get(key, ()):
        score = len(tokens & other)/sqrt(max(1,len(tokens)*len(other)))
        scores[topic] = max(scores[topic],score)
    top = scores.most_common(2)
    if not top or top[0][1] < 0.55 or len(top)>1 and top[0][1]-top[1][1]<0.12:
        return ""
    correct = str(is_same_answer(row["correct_answer"],row["student_answer"])).lower()
    for hint,count in hints[key,top[0][0],correct].most_common():
        if count >= 2 and len(hint)<=140 and not leaks_answer(hint,row["correct_answer"],""):
            return hint
    return ""

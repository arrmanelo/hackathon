"""Apply a bilingual, subject-scoped lesson only when its task cues agree."""
import json
import re
from functools import lru_cache
from pathlib import Path
from app.leak import is_same_answer, leaks_answer


@lru_cache(maxsize=1)
def lessons():
    path = Path(__file__).with_name("lessons.json")
    index = {}
    for entry in json.loads(path.read_text(encoding="utf8")):
        cues = [re.compile(p, re.I) for p in entry["cues"]]
        index.setdefault(entry["subject"], []).append((cues, entry))
    return index


def lesson(row):
    matched = [entry for cues, entry in lessons().get(row["subject"], [])
               if all(cue.search(row["task"]) for cue in cues)]
    if len(matched) > 1:
        # Prefer a conditional-probability lesson that also identifies the experiment.
        if all(e["subject"] == "math" and any("ықтимал" in p for p in e["cues"]) for e in matched):
            matched = [e for e in matched if len(e["cues"]) > 2]
    if len(matched) != 1:
        return None
    diagnosis, first, second, check = matched[0][row["language"]]
    if is_same_answer(row["student_answer"], row["correct_answer"]):
        diagnosis = "Жауабың дұрыс." if row["language"] == "kk" else "Ответ верный."
    if any(leaks_answer(s, row["correct_answer"]) for s in (diagnosis, first, second, check)):
        return None
    return dict(diagnosis=diagnosis, hint_steps=[first, second], check_question=check)

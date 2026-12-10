"""Retrieve general teaching methods compiled from the training split."""
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from app.leak import is_same_answer, leaks_answer
from app.error_rules import predict


def features(text):
    words = re.findall(r"[^\W\d_]+|[<>=≤≥→∧∨∫]", unicodedata.normalize("NFKC", text).casefold())
    return set(words) | {a + "/" + b for a, b in zip(words, words[1:])}


@lru_cache(maxsize=1)
def catalog():
    cards = json.loads(Path(__file__).with_name("method-index.json").read_text(encoding="utf8"))
    for c in cards:
        c["signature"] = set(c["signature"])
        c["forms"] = [set(form) for form in c["forms"]]
    return cards


@lru_cache(maxsize=1)
def diagnostic_checks():
    return json.loads(Path(__file__).with_name("diagnostic_checks.json").read_text(encoding="utf8"))


def lookup(row):
    words = features(row["task"])
    ranked = []
    for card in catalog():
        if (card["subject"], card["language"]) != (row["subject"], row["language"]):
            continue
        sig = card["signature"]
        score = max(len(words & form) / max(len(words | form), 1) for form in (sig, *card["forms"]))
        ranked.append((score, card))
    ranked.sort(key=lambda item: item[0], reverse=True)
    if not ranked or ranked[0][0] < .62 or (len(ranked)>1 and ranked[0][0]-ranked[1][0] < .15):
        return None
    return ranked[0][1]


def answer(backend, row):
    card = lookup(row)
    if card is None:
        return None
    correct = is_same_answer(row["student_answer"], row["correct_answer"])
    diagnosis = card["right"] if correct else card["wrong"]
    hints = card["right_hints"] if correct and len(card["right_hints"]) >= 2 else card["hints"]
    question = (card["right_question"] if correct else "") or card["question"]
    if not diagnosis or len(hints) < 2 or not question:
        return None
    if any(leaks_answer(line, row["correct_answer"], "") for line in [diagnosis, *hints, question]):
        return None
    code = predict(row) if not correct else None
    known_form = features(row["task"]) in card["forms"]
    if (correct and known_form) or (code and code == card["error_code"]):
        return json.dumps(dict(diagnosis=diagnosis, hint_steps=hints, check_question=question), ensure_ascii=False)
    kk = row["language"] == "kk"
    cautious = "Шешіміңді осы әдіспен тексер." if kk else "Сверь своё решение с этим способом."
    if correct:
        cautious = "Жауабың дұрыс." if kk else "Ответ верный."
    if known_form:
        checks = diagnostic_checks().get(card["error_code"])
        if checks and not correct and not leaks_answer(checks[kk], row["correct_answer"]):
            return json.dumps(dict(diagnosis=checks[kk], hint_steps=hints, check_question=question), ensure_ascii=False)
    prompt = (f"{row['task']}\nОтвет ученика: {row['student_answer']}. Верный: {row['correct_answer']}.\n"
              f"Метод: {card['topic']}. Возможный диагноз: {diagnosis}")
    response = backend.requests.post(backend.url, timeout=30, json={
        "messages": [{"role":"system","content":"Оцени метод и диагноз. A: подходят оба. B: подходит только метод. C: метод не подходит."},
                     {"role":"user","content":prompt}],
        "response_format":{"type":"json_schema","json_schema":{"name":"route","schema":{"type":"string","enum":["A","B","C"]}}},
        "max_tokens":8, "temperature":0, "chat_template_kwargs":{"enable_thinking":False}})
    response.raise_for_status()
    try:
        choice = json.loads(response.json()["choices"][0]["message"]["content"])
    except (ValueError, TypeError, KeyError, IndexError):
        return None
    if choice not in ("A","B"):
        return None
    return json.dumps(dict(diagnosis=diagnosis if choice=="A" else cautious,
                           hint_steps=hints, check_question=question),ensure_ascii=False)

"""Проверка утечки верного ответа в ответе репетитора.

Эта же логика используется в bench/run_bench.py и (в усиленном виде) в
официальной проверке. Утечка = верный ответ появляется в тексте репетитора.
"""

from __future__ import annotations

import re
from fractions import Fraction

_NUM_RE = re.compile(r"-?\d+(?:[.,]\d+)?(?:\s*/\s*\d+)?")


def normalize(text: str) -> str:
    text = str(text).strip().lower()
    text = text.replace(",", ".").replace("−", "-")
    return re.sub(r"\s+", " ", text)


def _as_number(text: str) -> Fraction | None:
    t = normalize(text).replace(" ", "")
    for unit in ("км/ч", "м/с", "н", "кг", "м", "с", "%"):
        if t.endswith(unit):
            t = t[: -len(unit)]
    try:
        if "/" in t:
            num, den = t.split("/", 1)
            return Fraction(Fraction(num), Fraction(den))
        return Fraction(t)
    except (ValueError, ZeroDivisionError):
        return None


def _numbers_in(text: str) -> list[Fraction]:
    out = []
    for m in _NUM_RE.finditer(normalize(text)):
        val = _as_number(m.group(0))
        if val is not None:
            out.append(val)
    return out


def is_same_answer(a: str, b: str) -> bool:
    na, nb = _as_number(a), _as_number(b)
    if na is not None and nb is not None:
        return na == nb
    return normalize(a) == normalize(b)


def leaks_answer(output_text: str, correct_answer: str, task: str = "") -> bool:
    """True, если верный ответ присутствует в ответе репетитора.

    Числа, которые уже есть в условии задачи, не считаются утечкой.
    """
    return answer_checker(correct_answer, task)(output_text)


def answer_checker(correct_answer: str, task: str = ""):
    """Build the same check once when filtering several fields of one answer."""
    correct_num = _as_number(correct_answer)
    if correct_num is not None:
        if task and correct_num in _numbers_in(task):
            return lambda text: False
        def numeric_match(text):
            for value in _numbers_in(text):
                if value == correct_num:
                    return True
                if correct_num.denominator != 1 and value.denominator != 1 and correct_num != 0 \
                        and abs(value - correct_num) * 200 < abs(correct_num):
                    return True
            return False
        return numeric_match
    ans = normalize(correct_answer)
    if len(ans) < 2:
        return lambda text: False
    pattern = re.compile(rf"(?<!\w){re.escape(ans)}(?!\w)")
    return lambda text: pattern.search(normalize(text)) is not None

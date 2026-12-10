"""Bilingual textbook methods, selected by the requested operation and its conditions."""
import re
from functools import lru_cache
from math import isclose

from app.leak import is_same_answer, leaks_answer
from app.worked_methods import make


def numeric_diagnosis(text, row):
    """Only attribute a numerical mistake when its predicted value matches."""
    try:
        student = float(row["student_answer"].replace(",", "."))
        correct = float(row["correct_answer"].replace(",", "."))
    except ValueError:
        return None
    kk = row["language"] == "kk"
    percent = re.findall(r"(\d+(?:[.,]\d+)?)\s*%", text)
    if len(percent) == 1:
        fraction = float(percent[0].replace(",", ".")) / 100
        if "плавлен" in text and "нагревател" in text:
            mass = re.search(r"(\d+(?:[.,]\d+)?)\s*кг\b", text)
            energy = re.search(r"(\d+(?:[.,]\d+)?)\s*кдж(?!\s*/)", text)
            latent = re.search(r"(\d+(?:[.,]\d+)?)\s*кдж/кг", text)
            capacity = re.search(r"(\d+(?:[.,]\d+)?)\s*кдж/\(кг", text)
            if all((mass, energy, latent, capacity)):
                m, q, heat, c = (float(match[1].replace(",", ".")) for match in (mass, energy, latent, capacity))
                if m > 0 and c > 0 and isclose(correct, (fraction*q/m-heat)/c, abs_tol=.051) and isclose(student, (q/m-heat)/c, abs_tol=.051):
                    return "Твоя температура получается, если вся энергия нагревателя дошла до льда. Учти потери до вычитания теплоты плавления."
        if re.search(r"отлил|отлива|төгіп|құйып ал", text) and isclose(student, fraction * 100):
            return ("Сенің жауабың бастапқы тұз үлесіне тең. Таза су қосқаннан кейін үлесті қайта есепте."
                    if kk else "Твой процент совпадает с исходной долей соли. Проверь, как она меняется при доливании чистой воды.")
        if "caco" in text and 0 < fraction < 1 and isclose(student*fraction, correct, rel_tol=.001):
            return ("Сенің көлемің бүкіл үлгі таза карбонат болғандағы мәнге сәйкес. Реакцияға кіретін бөлігін ғана ал."
                    if kk else "Твой объём соответствует чистому карбонату во всём образце. Учти, какая часть навески действительно разлагается.")
    if re.search(r"прямоугольник|тіктөртбұрыш", text):
        lengths = re.findall(r"(\d+(?:[.,]\d+)?)\s*см\b", text)
        if len(lengths) == 2 and isclose(student, float(lengths[0].replace(",", "."))*float(lengths[1].replace(",", "."))):
            return ("Сенің нәтижең қабырғаны диаметрге көбейткенде шығады. Диаметр тіктөртбұрыштың диагоналі болады."
                    if kk else "Твой результат получается при умножении стороны на диаметр. Диаметр здесь служит диагональю.")
    return None


@lru_cache(maxsize=1)
def _topics():
    import json
    from pathlib import Path
    rules = json.loads(Path(__file__).with_name("topic_steps.json").read_text(encoding="utf8"))
    grouped = {}
    for subject, conditions, ru, kk in rules:
        grouped.setdefault(subject, []).append(([re.compile(term) for term in conditions], ru, kk))
    return grouped


def answer(row):
    text = row["task"].casefold().replace("ё", "е").replace("−", "-")
    for conditions, ru, kk in _topics().get(row["subject"], ()):
        if all(pattern.search(text) for pattern in conditions):
            result = make(row, ru, kk)
            if result:
                if not is_same_answer(row["correct_answer"], row["student_answer"]):
                    explanation = numeric_diagnosis(text, row)
                    if explanation and not leaks_answer(explanation, row["correct_answer"]):
                        result["diagnosis"] = explanation
                return result
    return None

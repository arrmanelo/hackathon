"""Packed, fixed-depth raster rows with byte alignment and no header."""
import re

from app.leak import is_same_answer
from app.worked_methods import make


def answer(row):
    if row["subject"] != "informatics":
        return None
    text = row["task"].casefold()
    if not ("пиксел" in text and "байт" in text and
            re.search(r"до целого числа байтов|до целого байта|бүтін байт", text)):
        return None
    colors = re.search(r"(\d+)\s+(?:оттенк|цвет|реңк|түс)", text)
    width = re.search(r"(?:строк\w* (?:содержит|по)|каждой строке|в строке|әр жолда)\s+(\d+)\s+пиксел", text)
    height = re.search(r"(\d+)\s+(?:строк|жол)", text)
    if not (colors and width and height):
        return None
    n, w, h = (int(m[1]) for m in (colors, width, height))
    if n < 2 or min(w, h) < 1:
        return None
    bits = (n - 1).bit_length()
    row_bytes = (w * bits + 7) // 8
    if not is_same_answer(str(row_bytes * h), row["correct_answer"]):
        return None
    once = is_same_answer(str((w*h*bits + 7)//8), row["student_answer"])
    return make(row, (
        "Твой размер получается, если округлить всё изображение один раз. По условию дополняется каждая строка." if once else "Проверь число бит на пиксель и где добавляются биты до границы байта.",
        "Найди наименьшую глубину b, при которой двух в степени b достаточно для всех оттенков. Умножь b на ширину в пикселях.",
        "Переведи биты одной строки в байты с округлением вверх. Только затем умножь на число строк.",
        "Могут ли свободные биты последнего байта одной строки хранить начало следующей при таком выравнивании?"), (
        "Жауабың бүкіл суреттің өлшемін бір рет қана дөңгелектегенде шығады. Шарт бойынша әр жол жеке толықтырылады." if once else "Бір пиксельдің бит санын және әр жолдың байтқа қалай толықтырылатынын тексер.",
        "Екінің b дәрежесі барлық түсті кодтауға жететін ең кіші b санын тап. Оны жолдағы пиксель санына көбейт.",
        "Бір жолдың бит санын байтқа айналдырып, жоғары қарай дөңгелекте. Содан кейін жол санына көбейт.",
        "Мұндай туралауда жолдың соңғы байтындағы бос биттерге келесі жолдың басын жазуға бола ма?"))

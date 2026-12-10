"""Evaluate small, typed school calculations before offering feedback about a mistake."""
import re
from bisect import bisect_left, bisect_right
from fractions import Fraction

from app.worked_methods import make


def number(text):
    text = text.strip().replace(",", ".").replace("−", "-")
    if not re.fullmatch(r"-?\d{1,10}(?:\.\d{1,8}|/\d{1,8})?", text):
        return None
    try:
        return Fraction(text)
    except ZeroDivisionError:
        return None


PART = re.compile(r"\d{1,3}\s*/\s*\d{1,3}|\d{1,3}(?:[.,]\d+)?\s*%|четверть\b|треть\b|половин[ауы]|жарты(?:сын|сы)?")


def parts(text):
    values = []
    for match in PART.finditer(text):
        token = match[0].replace(" ", "")
        if token.startswith("четверт"):
            val = Fraction(1, 4)
        elif token.startswith("треть"):
            val = Fraction(1, 3)
        elif token.startswith(("половин", "жарты")):
            val = Fraction(1, 2)
        elif token.endswith("%"):
            parsed = number(token[:-1])
            val = parsed / 100 if parsed is not None else None
        else:
            val = number(token)
        if val is None or not 0 < val < 1:
            return []
        values.append(val)
    return values


def explain(row, result, wrong_result, ru, kk):
    if result != number(row["correct_answer"]):
        return None
    specific = wrong_result is not None and number(row["student_answer"]) == wrong_result
    def steps(lesson):
        generic, observed, *rest = lesson
        return (observed if specific else generic, *rest)
    return make(row, steps(ru), steps(kk))


def nested_share(row, text):
    split = re.split(r"среди остальн\w*|из оставшихс[яь]|қалғандар(?:ының|дың)|қалғанының", text)
    if len(split) != 2 or not re.search(r"дол[яю]|какая часть|үлес", text):
        return None
    first, second = map(parts, split)
    if len(first) != 1 or len(second) != 1:
        return None
    return explain(row, (1-first[0])*second[0], second[0], (
        "Проверь, к какой группе относится каждая доля.",
        "Твоя дробь совпадает с долей внутри оставшейся группы. В задаче знаменателем служат все участники.",
        "Прими всю группу за единицу. Вычти долю первой группы, чтобы найти долю оставшихся.",
        "Умножь долю оставшихся на долю нужной категории внутри них.",
        "Если уменьшить оставшуюся группу при той же доле внутри неё, как изменится доля категории среди всех?"), (
        "Әр үлес қай топқа қатысты екенін тексер.",
        "Сенің бөлшегің қалған топ ішіндегі үлеске тең. Сұрақта барлық қатысушылар алынады.",
        "Барлық топты бір бүтін деп ал. Одан бірінші топтың үлесін шегеріп, қалған бөлікті тап.",
        "Қалған бөлікті оның ішіндегі керекті санаттың үлесіне көбейт.",
        "Ішкі үлесі өзгермей, қалған топ кішірейсе, барлық қатысушылар арасындағы үлес қалай өзгереді?"))


MASS = re.compile(r"(?<![\d.,−-])(\d{1,8}(?:[.,]\d{1,6})?)\s*(кг|г)\b")


def tare(row, text):
    if not re.search(r"пуст\w*|бос\b", text) or not re.search(r"убрал|выли|отсып|алып таста|төгі", text):
        return None
    masses = list(MASS.finditer(text))
    fractions = parts(text)
    if len(masses) != 2 or len(fractions) != 1:
        return None
    if not re.search(r"пуст\w*|бос\b", text[:masses[0].start()]):
        return None
    unit = re.search(r"\b(кг|г|килограмм\w*|грамм\w*)\b", text[masses[1].end():])
    if not unit:
        return None
    scale = 1000 if unit[1].startswith(("кг","килограмм")) else 1
    empty, full = [number(m[1])*(1000 if m[2]=="кг" else 1) for m in masses]
    if full <= empty:
        return None
    kept = 1 - fractions[0]
    return explain(row,(empty+(full-empty)*kept)/scale, full*kept/scale, (
        "При удалении части содержимого масса самой тары сохраняется.",
        "Твоё число получается при уменьшении общей массы вместе с тарой. Убрали только часть содержимого.",
        "Приведи массы к одной единице. Из полной массы вычти массу пустой тары.",
        "Умножь массу содержимого на оставшуюся долю и верни массу пустой тары. Переведи результат в нужную единицу.",
        "Какой должна стать общая масса, если убрать всё содержимое?"), (
        "Ішіндегінің бір бөлігі алынғанда ыдыстың өз массасы өзгермейді.",
        "Сенің нәтижең ыдыс массасын да бірге азайтқанда шығады. Тек ішіндегінің бір бөлігі алынды.",
        "Массаларды бір өлшем бірлігіне келтір. Толық массадан бос ыдыстың массасын шегер.",
        "Ішіндегінің массасын қалған үлеске көбейт те, бос ыдыс массасын қайта қос. Сұралған бірлікке келтір.",
        "Ішіндегінің бәрін алғанда жалпы масса қандай болуға тиіс?"))


def water_reaction(row, text):
    if not re.search(r"остал\w*|избыт\w*|артыл\w*|қалғ\w*", text) or not re.search(r"\bвод[ауы]\b|\bсу\b", text):
        return None
    masses = {}
    for match in MASS.finditer(text):
        tail = text[match.end():].lstrip()
        if tail.startswith(("водород", "сутек")):
            element = "h"
        elif tail.startswith(("кислород", "оттек")):
            element = "o"
        else:
            return None
        if match[2] != "г" or element in masses:
            return None
        masses[element] = number(match[1])
    if masses.keys() != {"h","o"} or not re.search(r"кислород\w* остал|остат\w* кислород|артылған оттек|оттек\w* қал", text):
        return None
    oxygen_used = 8*masses["h"]
    if masses["o"] < oxygen_used:
        return None
    return explain(row, masses["o"]-oxygen_used, masses["h"]+oxygen_used, (
        "Сравни количество израсходованного кислорода и остаток избытка.",
        "Твоё число совпадает с массой образовавшейся воды. Требуется остаток кислорода.",
        "Уравняй H₂ + O₂ → H₂O. Переведи массу водорода в моли, а по коэффициентам найди моли кислорода, вступившего в реакцию.",
        "Переведи это количество кислорода в граммы и вычти из начальной массы кислорода.",
        "Если водород израсходован полностью, как проверить баланс массы воды и оставшегося газа?"), (
        "Жұмсалған оттектің массасы мен артылған оттектің массасын ажырат.",
        "Сенің саның түзілген судың массасына тең. Сұралғаны — артылған оттек.",
        "H₂ + O₂ → H₂O теңдеуін теңестір. Сутек массасын мольге айналдырып, коэффициенттер арқылы жұмсалған оттектің моль санын тап.",
        "Жұмсалған оттекті грамға айналдырып, бастапқы оттек массасынан шегер.",
        "Сутек толық жұмсалса, су мен артылған газ массалары арқылы масса балансын қалай тексересің?"))


def boundary(row, text):
    if not re.search(r"отсортир|упорядоч|сұрыптал", text):
        return None
    seq = re.search(r"\[\s*(-?\d+(?:\s*,\s*-?\d+){1,80})\s*\]", text)
    target = re.search(r"(?:числа|значения|элемента)\s+(-?\d+)|(-?\d+)\s+санының",text)
    if not seq or not target:
        return None
    values = list(map(int, seq[1].split(",")))
    value = int(target[1] or target[2])
    if values != sorted(values) or value not in values:
        return None
    first = bool(re.search(r"перв\w* позиц|перв\w* индекс|бірінші ор",text))
    last = bool(re.search(r"последн\w* позиц|последн\w* индекс|соңғы ор",text))
    zero = bool(re.search(r"с нуля|нөлден", text))
    one = bool(re.search(r"с единицы|бірден", text))
    if first == last or one == zero:
        return None
    index = bisect_left(values, value) if first else bisect_right(values, value)-1
    middle = (len(values)-1)//2
    direction = ("левый", "сол") if first else ("правый", "оң")
    ru, kk = direction
    return explain(row,index+int(one), middle+int(one) if values[middle]==value and middle!=index else None, (
        "Совпадение по значению ещё не определяет нужную границу группы повторов.",
        "Твой индекс соответствует совпадению в середине. Проверь, на нужной ли границе группы оно стоит.",
        f"Найди группу соседних одинаковых значений. Выбери её {ru} край.",
        "Отсчитай позицию выбранного элемента от начала с указанной в условии базой индексации.",
        "Как по соседнему элементу или краю списка убедиться, что найдена именно нужная граница?"), (
        "Мәннің сәйкес келуі қайталанған топтың қажетті шекарасын әлі анықтамайды.",
        "Сенің индексің ортадағы сәйкес элементті көрсетеді. Оның топтың қажетті шетінде тұрғанын тексер.",
        f"Қатар тұрған бірдей мәндер тобын тап. Топтың {kk} жақ шетін таңда.",
        "Шеткі элементтің орнын тізім басынан, шарттағы индекстеу ережесімен сана.",
        "Көршілес элементке немесе тізімнің шетіне қарап, дұрыс шекараны қалай тексересің?"))


METHODS = {"math": nested_share, "physics": tare, "chemistry": water_reaction, "informatics": boundary}


def answer(row):
    method = METHODS.get(row["subject"])
    if method and len(row["task"]) <= 4000:
        return method(row, row["task"].casefold().replace("ё","е"))

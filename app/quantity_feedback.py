"""Explain a unit conversion or scaling step only after checking the arithmetic."""
import re

from app.verified_steps import explain, number


def quantity(text, units):
    matches = re.findall(r"(?<![\w.,/−-])(\d{1,9}(?:[.,]\d{1,7})?)\s*(" + units + r")(?!\w)", text)
    if len(matches) == 1:
        value, unit = matches[0]
        return number(value), unit
    return None, None


def concentration(row, text):
    if not re.search(r"моляр\w*\s+концентрац|молярл\w*\s+концентрац", text):
        return None
    if not re.search(r"моль\s*/\s*л\b", text) or re.search(r"растворител|еріткіш|пуст\w* сосуд", text):
        return None
    amount, amount_unit = quantity(text, "ммоль|моль")
    volume, unit = quantity(text, "мл|л")
    if not amount or not volume:
        return None
    if amount_unit == "ммоль":
        amount /= 1000
    if unit == "мл":
        volume /= 1000
    vessel = bool(re.search(r"ыдыс|сосуд", text))
    return explain(row, amount / volume, volume / amount, (
        "Проверь, какую величину делишь на объём.",
        "Твоё число получается при делении объёма на количество вещества. Это литры на моль.",
        ("Уточни, занимает ли раствор весь указанный объём сосуда. Для расчёта нужен объём самого раствора в литрах."
         if vessel else "Возьми количество растворённого вещества в молях и конечный объём раствора в литрах."),
        "Раздели количество вещества на объём раствора: c = n/V.",
        "Что произойдёт с концентрацией, если тот же раствор разбавить водой?"), (
        "Көлемге қандай шаманы бөлетініңді тексер.",
        "Сенің саның көлемді зат мөлшеріне бөлгенде шығады. Бұл литр/моль бірлігін береді.",
        ("Ерітінді ыдыстың көрсетілген көлемін толық алып тұр ма? Есепке ерітіндінің өз көлемін литрмен ал."
         if vessel else "Еріген зат мөлшерін мольмен, дайын ерітіндінің көлемін литрмен ал."),
        "Зат мөлшерін ерітіндінің көлеміне бөл: c = n/V.",
        "Осы ерітіндіге су қосқанда концентрация қалай өзгереді?"))


def transmission(row, text):
    if not re.search(r"в секунду|каждую секунду|/с\b|секундына|әр секунд", text):
        return None
    if not re.search(r"сколько бит|битах|неше бит|қанша бит|битпен", text):
        return None
    rate, _ = quantity(text, r"байт(?:ов|а)?")
    duration, unit = quantity(text, r"секунд(?:ы|у|а)?|с|минут(?:ы|у|а)?|мин")
    if not rate or not duration:
        return None
    byte_count = rate * duration * (60 if unit.startswith("мин") else 1)
    return explain(row, byte_count * 8, byte_count, (
        "Проверь единицу, в которой у тебя получился объём.",
        "Твоё число уже учитывает время передачи. Получился объём в байтах, а вопрос задан в битах.",
        "Переведи время в секунды и умножь его на число байтов за секунду.",
        "В каждом байте восемь бит. Умножь найденный объём в байтах на восемь.",
        "Почему при переходе от байтов к битам число увеличивается?"), (
        "Дерек көлемі қандай бірлікпен шыққанын тексер.",
        "Сенің саның жіберу уақытын ескергендегі байт санына тең. Сұрақта бит саны сұралған.",
        "Уақытты секундпен алып, оны секундына жіберілетін байт санына көбейт.",
        "Әр байтта сегіз бит бар. Шыққан байт санын сегізге көбейт.",
        "Байттан битке өткенде сан неліктен артады?"))


def square(row, text):
    if not re.search(r"квадрат|шаршы", text) or not re.search(r"сторон|қабырға", text):
        return None
    if not re.search(r"площад|аудан", text) or not re.search(r"на сколько процент|на сколько %|неше пайыз|қанша пайыз", text):
        return None
    changes = re.findall(r"(\d+(?:[.,]\d+)?)\s*%", text)
    if len(changes) != 1:
        return None
    p = number(changes[0])
    grow = bool(re.search(r"увелич|удлин|ұзар|арттыр", text))
    shrink = bool(re.search(r"уменьш|укорот|қысқар|кеміт", text))
    if grow == shrink or p is None or p <= 0 or (shrink and p >= 100):
        return None
    scale = 1 + (p if grow else -p) / 100
    return explain(row, abs(scale**2 - 1) * 100, 2 * p, (
        "Проверь, как меняются оба множителя в формуле площади.",
        "Твоё число равно удвоенному проценту изменения стороны. При перемножении новых сторон появляется ещё произведение их изменений.",
        "Раздели новую сторону на исходную: к единице прибавь или от неё вычти долю изменения.",
        "Возведи этот коэффициент в квадрат. Найди его расстояние от единицы и переведи эту разницу в проценты.",
        "Почему коэффициент изменения стороны в формуле площади появляется дважды?"), (
        "Аудан формуласындағы екі көбейткіштің де өзгерісін ескер.",
        "Сен жазған пайыз қабырға өзгерісін екі еселегенге тең. Екі жаңа қабырғаны көбейткенде өзгерістердің көбейтіндісі де шығады.",
        "Жаңа қабырғаның бастапқы қабырғаға қатынасын тап: бірге өзгеріс үлесін қос немесе бірден шегер.",
        "Осы қатынасты квадратта. Нәтиже мен бірдің айырмасының модулін пайызға айналдыр.",
        "Неліктен қабырғаның өзгеру коэффициенті аудан формуласында екі рет қолданылады?"))


METHODS = {"chemistry": concentration, "informatics": transmission, "math": square}


def answer(row):
    method = METHODS.get(row["subject"])
    if method is None or len(row["task"]) > 1500:
        return None
    text = row["task"].casefold().replace("ё", "е")
    # Additional numerical conditions may describe a multi-stage problem.
    if len(re.findall(r"\d+(?:[.,]\d+)?", text)) != (1 if method is square else 2):
        return None
    return method(row, text)

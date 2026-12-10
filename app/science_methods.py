"""Short bilingual explanations of specific calculation errors."""
import re
from itertools import product
from app.leak import is_same_answer
from app.worked_methods import make


ATOMIC_MASS = {"H": 1, "C": 12, "N": 14, "O": 16, "Na": 23, "Mg": 24,
               "Al": 27, "P": 31, "S": 32, "Cl": 35.5, "K": 39, "Ca": 40,
               "Fe": 56, "Cu": 64}
SUBSCRIPTS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")


def composition(formula):
    plain = formula.translate(SUBSCRIPTS)
    tokens = re.findall(r"[A-Z][a-z]?|[()]|[1-9][0-9]*", plain)
    if len(plain) > 100 or "".join(tokens) != plain:
        return {}
    stack = [{}]
    i = 0
    while i < len(tokens):
        token = tokens[i]
        i += 1
        if token == "(":
            stack.append({})
            continue
        if token == ")" and len(stack) > 1 and stack[-1]:
            group = stack.pop()
        elif token in ATOMIC_MASS:
            group = {token: 1}
        else:
            return {}
        count = 1
        if i < len(tokens) and tokens[i].isdigit():
            count = int(tokens[i])
            i += 1
        for element, n in group.items():
            stack[-1][element] = stack[-1].get(element, 0) + n * count
    return stack[0] if len(stack) == 1 else {}


def near(text, expected, tolerance):
    try:
        return abs(float(text.strip().replace(",", ".")) - expected) <= tolerance
    except ValueError:
        return False


def particles(row, task):
    if not re.search(r"сколько\s+(?:молекул|формульных единиц)|неше\s+(?:молекула|формулалық бірлік)",task,re.I) or "10²³" not in task:
        return None
    candidates = {m[0] for m in re.finditer(r"(?<![A-Za-z])(?:[A-Z][a-z]?[₀-₉0-9]*|\((?:[A-Z][a-z]?[₀-₉0-9]*)+\)[₀-₉0-9]+)+", task)
                  if composition(m[0]) and m[0] not in {"N", "A"}}
    grams = re.findall(r"(?<![-−\d])(\d+(?:[,.]\d+)?)\s*г\b",task)
    const = re.search(r"N_A\s*=\s*(\d+(?:[,.]\d+)?)\s*[·×]\s*10²³",task)
    if len(candidates) != 1 or len(grams)!=1 or not const:
        return None
    formula = candidates.pop()
    atoms = composition(formula)
    mass = float(grams[0].replace(",","."))
    molar = sum(ATOMIC_MASS[e]*n for e,n in atoms.items())
    avogadro = float(const[1].replace(",","."))
    if min(mass,molar,avogadro)<=0 or not near(row["correct_answer"],avogadro*mass/molar,.00501):
        return None
    flipped = near(row["student_answer"],avogadro*molar/mass,.00501)
    return make(row, (
        "Полученное число соответствует перевёрнутому отношению M/m. Проверь единицы." if flipped else "Проверь переход от массы к количеству вещества и от молей к частицам.",
        f"В формуле {formula} посчитай атомы каждого элемента. Индекс за скобкой умножает всю группу. Сложи их массы, чтобы найти молярную массу M.",
        "Раздели массу образца на M, чтобы получить моли. Умножь количество молей на постоянную Авогадро и запиши коэффициент при указанной степени десяти.",
        "Если массу того же вещества удвоить, как изменится число частиц?"), (
        "Шыққан сан M/m қатынасына сәйкес келеді. Өлшем бірліктерін тексер." if flipped else "Массадан зат мөлшеріне, одан бөлшектер санына қалай өткеніңді тексер.",
        f"{formula} формуласында жақшадан кейінгі индекс бүкіл топқа қатысты. Әр элементтің атом санын ескеріп, молярлық массаны тап.",
        "Үлгінің массасын M-ге бөліп, зат мөлшерін тап. Оны Авогадро тұрақтысына көбейтіп, сұралған ондық дәреженің алдындағы коэффициентті жаз.",
        "Осы заттың массасын екі есе арттырса, бөлшектер саны қалай өзгереді?"))


def chemistry(row):
    task = row["task"]
    text = task.casefold()
    if "молекул" in text or "формульн" in text or "формулалық" in text:
        result = particles(row, task)
        if result:
            return result
    if ("энтальпи" in text and re.search(r"образования|түзілу",text)
            and re.search(r"сгорани|жанған|жануы",text) and re.search(r"теплот|жылу",text)):
        fuels = re.findall(r"(?<![A-Za-z])C[₂-₉2-9]*H[₀-₉0-9]+(?![A-Za-z₀-₉0-9])", task)
        counts = composition(fuels[0]) if len(fuels) == 1 else {}
        carbon, hydrogen = counts.get("C", 0), counts.get("H", 0)
        ru_step = "Уравняй реакцию полного сгорания. Для каждой стороны умножь энтальпию образования каждого вещества на его коэффициент."
        kk_step = "Толық жану теңдеуін теңестір. Екі жақтағы әр заттың түзілу энтальпиясын оның коэффициентіне көбейт."
        if carbon and hydrogen and hydrogen % 2 == 0:
            ru_step = f"На моль {fuels[0]} образуется {carbon} моль CO₂ и {hydrogen // 2} моль H₂O. Умножь энтальпию образования каждого продукта на его коэффициент."
            kk_step = f"{fuels[0]} затының бір молі жанғанда {carbon} моль CO₂ және {hydrogen // 2} моль H₂O түзіледі. Әр өнімнің түзілу энтальпиясын өз коэффициентіне көбейт."
        return make(row, (
            "Проверь коэффициенты при энтальпиях образования и количество сгорающего вещества.",
            ru_step,
            "Из суммы для продуктов вычти сумму для реагентов. Пересчитай на массу образца с учётом коэффициента топлива. Выделившуюся теплоту укажи по модулю.",
            "Что произойдёт с количеством выделенной теплоты при удвоении массы топлива?"), (
            "Түзілу энтальпияларының алдындағы коэффициенттерді және жанған заттың мөлшерін тексер.",
            kk_step,
            "Өнімдер қосындысынан реагенттер қосындысын азайт. Отынның коэффициентін ескеріп, үлгі массасына қайта есепте. Бөлінген жылудың модулін жаз.",
            "Отынның массасы екі есе артса, бөлінетін жылу қалай өзгереді?"))
    if re.search(r"массовую долю|массовая доля|массалық үлес",text) and re.search(r"г/моль",text) and re.search(r"%|процент|пайыз",text):
        return make(row, (
            "Проверь вклад всех атомов указанного элемента в молярную массу соединения.",
            "Прочитай индекс элемента в формуле. Умножь его атомную массу на число его атомов в формульной единице.",
            "Раздели этот вклад на молярную массу всего соединения и переведи долю в проценты.",
            "Что получится, если сложить массовые доли всех элементов соединения?"), (
            "Көрсетілген элементтің барлық атомдары қосылыстың молярлық массасына қандай үлес қосатынын тексер.",
            "Формуладан элементтің атом санын анықта. Оның атомдық массасын осы санға көбейт.",
            "Шыққан шаманы қосылыстың толық молярлық массасына бөліп, үлесті пайызға айналдыр.",
            "Қосылыстағы барлық элементтердің массалық үлестерін қоссаң, не шығады?"))
    return None


def informatics(row):
    text = row["task"].casefold().replace("−","-")
    if "→" in text and re.search(r"таблиц\w* истинности|ақиқат кесте", text):
        ru_rule = "Проверь столбец импликации: условие ложно лишь при истинной посылке и ложном следствии."
        kk_rule = "Импликация бағанын тексер: алғышарт ақиқат, ал салдар жалған болғанда ғана импликация жалған."
        nested = re.search(r"\(([a-z])\s*→\s*([a-z])\)\s*→\s*([a-z])\b", text)
        if (nested and len(set(nested.groups())) == 3 and text.count("→") == 2
                and not re.search(r"[¬∧∨↔⊕]", text) and re.search(r"«истина»|«ақиқат»",text)):
            values = list(product((False, True), repeat=3))
            true_count = sum(not (not a or b) or c for a,b,c in values)
            and_count = sum(a and b and c for a,b,c in values)
            if is_same_answer(str(true_count), row["correct_answer"]) and is_same_answer(str(and_count), row["student_answer"]):
                ru_rule = "Такое число строк получилось бы при замене обеих стрелок на «и». Сравни эти операции на строке с ложной посылкой."
                kk_rule = "Екі жебені де «және» амалымен ауыстырсаң, осындай жол саны шығады. Алғышарты жалған жолда екі амалды салыстыр."
        return make(row, (
            ru_rule,
            "Выпиши все комбинации значений переменных. Для каждой строки отдельно вычисли выражения в скобках.",
            "Найди посылку и следствие каждой стрелки. Затем выполни оставшиеся операции и посчитай строки с нужным значением в последнем столбце.",
            "Каким будет значение импликации при ложной посылке независимо от следствия?"), (
            kk_rule,
            "Айнымалылар мәндерінің барлық комбинациясын жаз. Әр жол үшін жақша ішіндегі өрнекті бөлек есепте.",
            "Әр жебенің алғышарты мен салдарын анықта. Қалған амалдарды орындап, соңғы бағанда сұралған мән кездесетін жолдарды сана.",
            "Алғышарт жалған болса, салдардың мәніне қарамастан импликацияның мәні қандай?"))
    if not re.search(r"дополнительн\w* код|қосымша код",text):
        return None
    width = re.search(r"\b(\d{1,2})\s*[- ]?бит",text)
    number = re.search(r"(?<![\d.])-\d+(?![\d.])",text)
    if not width or not number:
        return None
    bits, value = int(width[1]),int(number[0])
    if not 2<=bits<=64 or not -(1<<(bits-1))<=value<0:
        return None
    mask = (1<<bits)-1
    if format(value & mask, f"0{bits}b") != row["correct_answer"].strip():
        return None
    inverse = format(mask ^ abs(value), f"0{bits}b")==row["student_answer"].strip()
    return make(row, (
        "Твоя запись совпадает с обратным кодом: после инверсии нужен ещё один шаг." if inverse else "Проверь разрядность и переход к дополнительному коду.",
        "Запиши модуль числа в двоичном виде и дополни запись слева нулями до нужной ширины.",
        "Инвертируй все биты и прибавь единицу, сохраняя заданную ширину.",
        "Если сложить код с записью модуля, что останется в младших разрядах заданной ширины?"), (
        "Жазбаң кері кодқа сәйкес келеді: биттерді терістеген соң тағы бір қадам қажет." if inverse else "Разряд санын және қосымша кодқа өту қадамын тексер.",
        "Санның модулін екілік түрде жазып, берілген разряд санына дейін сол жағына нөлдер қос.",
        "Барлық битті терістеп, бірді қос. Нәтиженің разряд саны өзгермеуі керек.",
        "Қосымша код пен модульдің екілік жазбасын қоссаң, берілген разрядтарда не қалады?"))

"""Tutoring for small programs and fixed-format representations."""
import ast
import ipaddress
from fractions import Fraction
import re

from app.leak import is_same_answer
from app.worked_methods import make


def _checked(row, value, ru, kk):
    if is_same_answer(str(value), row["correct_answer"]):
        return make(row, ru, kk)
    return None


def _loop(row, task):
    header, separator, source = task.partition("\n")
    if not separator or len(source) > 1800:
        return None
    parameter = re.search(r"\b([a-zA-Z_]\w*)\s*=\s*(\d{1,8})\b", header)
    if not parameter or not re.search(r"сколько раз|неше рет|число выполнен", header, re.I):
        return None
    n = int(parameter[2])
    limit = re.escape(parameter[1])
    try:
        code = ast.unparse(ast.parse(source.strip("\r\n")))
    except (SyntaxError, ValueError, RecursionError):
        return None
    # Canonical indentation distinguishes a reset on every outer pass from one outside it.
    name = r"[a-zA-Z_]\w*"
    outer = rf"for (?P<outer>{name}) in range\({limit}\):\n"
    start = rf"(?P<counter>{name}) = \d+\n"
    nested = re.match(start + outer, code)
    indent = "    " if nested else ""
    scaling = (start + (outer if nested else "") + indent + rf"(?P<var>{name}) = (?P<seed>\d+)\n"
               + indent + rf"while (?P=var) (?P<op><=?) {limit}:\n"
               + indent + r"    (?P=counter) \+= 1\n" + indent + r"    (?P=var) \*= (?P<factor>\d+)")
    match = re.fullmatch(scaling, code)
    if match:
        var, op = match["var"], match["op"]
        value, factor = int(match["seed"]), int(match["factor"])
        names = [match["counter"], var, parameter[1]] + ([match["outer"]] if nested else [])
        if len(set(names)) != len(names) or value <= 0 or factor <= 1:
            return None
        power_count = 0
        while (value < n if op == "<" else value <= n):
            power_count += 1
            value *= factor
        ru_end = ("Внешний range делает отдельный проход для каждого своего индекса. "
                  "На каждом проходе переменная внутреннего цикла получает исходное значение: умножь длину одной трассировки на число внешних проходов."
                  if nested else "Число записанных значений, для которых условие ещё истинно, равно числу прибавлений к счётчику.")
        kk_end = ("Сыртқы range әр индекс үшін бір рет өтеді. Әр өткенде ішкі цикл айнымалысы қайта бастапқы мәнін алады. "
                  "Бір ішкі тізбектің ұзындығын сыртқы өтулер санына көбейт."
                  if nested else "Шарт ақиқат болатын жазылған мәндер саны санауышқа қосулар санына тең.")
        return _checked(row, power_count * (n if nested else 1), (
            "Проследи изменение переменной в условии while отдельно от прибавления к счётчику.",
            f"Начни с присвоенного значения {var}. Перед каждым проходом проверяй {var} {op} {parameter[1]}. После прохода умножай {var} на множитель из кода.",
            ru_end, "Исполнится ли тело для первого значения, которое уже не удовлетворяет условию?"), (
            "While шартындағы айнымалының өзгерісін санауышқа қосылатын саннан ажырат.",
            f"{var} айнымалысының бастапқы мәнінен баста. Әр өтудің алдында {var} {op} {parameter[1]} шартын тексер. Өткен соң {var} мәнін кодтағы көбейткішке көбейт.",
            kk_end, "Шарт алғаш рет жалған болғанда цикл денесі орындала ма?"))
    if nested:
        triangle = re.fullmatch(start + outer + rf"    for (?P<inner>{name}) in range\((?P<bounds>[^)]+)\):\n    " + r"    (?P=counter) \+= 1", code)
        if triangle:
            index = triangle["outer"]
            if len({index, triangle["inner"], triangle["counter"], parameter[1]}) != 4:
                return None
            lengths = {index: n * (n - 1) // 2, f"{index}, {parameter[1]}": n * (n + 1) // 2}
            if triangle["bounds"] not in lengths:
                return None
            return _checked(row, lengths[triangle["bounds"]], (
                "Длина внутреннего диапазона зависит от внешнего индекса.",
                "Для каждого внешнего индекса выпиши начало и конец внутреннего range. Конечное значение в диапазон не входит.",
                "Найди число целых значений в каждом диапазоне и сложи эти длины: каждое значение даёт одно выполнение строки.",
                "Сколько проходов сделает range, если начало совпадёт с концом?"), (
                "Ішкі аралықтың ұзындығы сыртқы индекске тәуелді.",
                "Әр сыртқы индекс үшін ішкі range аралығының басы мен соңын жаз. Соңғы шекара аралыққа кірмейді.",
                "Әр аралықтағы бүтін мәндер санын тауып, осы ұзындықтарды қос. Әр мән үшін жол бір рет орындалады.",
                "Аралықтың басы мен соңы тең болса, range неше рет өтеді?"))
    return None


_RECURSION = re.compile(
    r"\bdef (?P<fn>[A-Za-z_]\w*)\((?P<var>[A-Za-z_]\w*)\):\s*return (?:\d+|(?P=var)) if (?P=var)\s*"
    r"(?P<op><=?)\s*(?P<base>\d{1,3}) else (?P=fn)\((?P=var)\s*-\s*(?P<a>\d{1,2})\)\s*\+\s*"
    r"(?P=fn)\((?P=var)\s*-\s*(?P<b>\d{1,2})\)(?=[.?!;\n]|$)")


def _recursion(row, task):
    if re.search(r"мемоизац|к[еэ]ш|cached?|lru_", task, re.I):
        return None
    m = _RECURSION.search(task)
    if not m:
        return None
    call = re.findall(rf"\b{m['fn']}\((\d{{1,3}})\)", task[m.end():])
    if len(call) != 1 or not re.search(r"вызов|вызван|шақыр", task[m.end():], re.I):
        return None
    a, b = int(m["a"]), int(m["b"])
    if min(a, b) < 1:
        return None
    terminal = int(m["base"]) - (m["op"] == "<")
    calls = {}
    for k in range(int(call[0]) + 1):
        calls[k] = 1 if k <= terminal else 1 + calls.get(k - a, 1) + calls.get(k - b, 1)
    children = f"T(k−{a}) + T(k−{b})"
    return _checked(row, calls[int(call[0])], (
        "Считай входы в функцию, включая вход, который сразу вернёт базовое значение.",
        f"Введи T(k) для числа вызовов. При условии {m['var']} {m['op']} {m['base']} считай один вход независимо от возвращаемого значения.",
        f"В другом случае к сумме {children} прибавь один за текущий вход. Заполняй таблицу от меньших аргументов к заданному; повторные вызовы входят в сумму.",
        "Чем число узлов в дереве вызовов отличается от значения, возвращаемого корневым вызовом?"), (
        "Функцияға кіру санын есепте; базалық мән бірден қайтарылғанда да кіру саналады.",
        f"Шақыру санын T(k) деп белгіле. {m['var']} {m['op']} {m['base']} шарты орындалса, қайтарылатын мәнге қарамастан бір кіру сана.",
        f"Басқа жағдайда {children} қосындысына ағымдағы кіру үшін бірді қос. Кестені кіші аргументтерден бастап толтыр; қайталанатын шақырулар да саналады.",
        "Шақыру ағашындағы төбе саны мен бастапқы шақырудың қайтарған мәнінің айырмасы неде?"))


def _hosts(row, task):
    if not re.search(r"сколько|число|количеств|неше|қанша", task) or not re.search(r"узл|хост|компьютер|түйін", task):
        return None
    prefix = re.findall(r"/(\d{1,2})\b", task)
    if len(prefix) == 1:
        bits = int(prefix[0])
    elif not prefix:
        mask = re.findall(r"\b255(?:\.\d{1,3}){3}\b", task)
        if len(mask) != 1:
            return None
        try:
            bits = ipaddress.IPv4Network("0.0.0.0/" + mask[0]).prefixlen
        except ValueError:
            return None
    else:
        return None
    if bits > 30 or "ipv6" in task:
        return None
    return _checked(row, 2 ** (32 - bits) - 2, (
        "Проверь, посчитаны все адреса блока или только адреса обычных устройств.",
        "Длина префикса — число ведущих единиц в маске. Вычти длину префикса из 32: оставшиеся биты выбирают адрес внутри подсети IPv4.",
        "Каждый такой бит имеет два состояния. Найди число комбинаций, затем исключи адрес сети и широковещательный адрес.",
        "Как различаются биты узла у двух крайних адресов подсети?"), (
        "Тұтас блоктағы адрес саны мен құрылғыларға берілетін адрес санын ажырат.",
        "Префикс ұзындығы — масканың басындағы бірліктер саны. Оны 32-ден шегер: қалған биттер IPv4 ішкі желісіндегі адресті таңдайды.",
        "Әр қалған бит екі күйде болады. Комбинациялар санын тауып, желі адресі мен кең таратылым адресін алып таста.",
        "Ішкі желінің екі шеткі адресіндегі түйін биттері қалай ерекшеленеді?"))


def _palette(row, task):
    if re.search(r"сжа[тл]|сығыл|қысыл|заголов|тақырып|выравнив|турала|прозрач|мөлдір", task):
        return None
    size = re.search(r"\b(\d{1,6})\s*[×xх*]\s*(\d{1,6})\b", task)
    colors = re.search(r"\b(\d{1,9})\s*(?:цвет|түс\b|түст)", task)
    if not size or not colors or not re.search(r"кбайт|кибайт|киб\b", task):
        return None
    width, height, levels = int(size[1]), int(size[2]), int(colors[1])
    if min(width, height) < 1 or levels <= 1:
        return None
    bits = width * height * (levels - 1).bit_length()
    if bits % 8:
        return None
    return _checked(row, Fraction(bits, 8 * 1024), (
        "Отдельно определи глубину цвета одного пикселя и количество пикселей.",
        "Найди минимальное число битов, для которого число двоичных комбинаций не меньше числа цветов палитры. Умножь ширину на высоту.",
        "Умножь число пикселей на глубину цвета. Переведи полученные биты сначала в байты, затем в запрошенные единицы.",
        "Когда увеличение числа цветов потребует ещё одного бита на пиксель?"), (
        "Бір пиксельдің түс тереңдігін және барлық пиксель санын бөлек анықта.",
        "Екілік комбинациялар саны палитрадағы түстер санынан кем болмайтындай ең аз бит санын тап. Енін биіктігіне көбейт.",
        "Пиксель санын түс тереңдігіне көбейт. Бит санын алдымен байтқа, кейін сұралған бірлікке айналдыр.",
        "Түстер санын арттырғанда қай кезде бір пиксельге қосымша бит қажет болады?"))


def _base(row, task):
    if not re.search(r"десятичн|ондық", task) or not re.search(r"перевед|перевести|аудар|түрлендір", task):
        return None
    match = re.findall(r"(?<![\w.,+-])([0-9a-f]{1,32})([₀-₉]{1,2})(?!\w)", task)
    if len(match) != 1:
        return None
    word, subscript = match[0]
    radix = int(subscript.translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")))
    if not 2 <= radix <= 16:
        return None
    try:
        value = int(word, radix)
    except ValueError:
        return None
    return _checked(row, value, (
        "Проверь позиционные веса цифр исходной записи.",
        "Возьми основание из нижнего индекса. Если запись содержит буквы, замени их числовыми значениями цифр.",
        "Читай цифры слева направо: начни с нуля, перед каждой новой цифрой умножь накопленное значение на основание и прибавь новую цифру.",
        "Почему при дописывании справа нуля к целому числу его значение умножается на основание?"), (
        "Бастапқы жазудағы цифрлардың орын салмағын тексер.",
        "Төменгі индекстен жүйенің негізін анықта. Әріптер кездессе, оларды осы жүйедегі цифрлық мәндеріне ауыстыр.",
        "Цифрларды солдан оңға қарай оқы. Нөлден баста; әр жаңа цифр алдында жиналған мәнді негізге көбейтіп, жаңа цифрдың мәнін қос.",
        "Бүтін санның оң жағына нөл тіркегенде мәні неліктен негізге көбейеді?"))


def answer(row):
    if row["subject"] != "informatics":
        return None
    task = row["task"].replace("−", "-")
    lower = task.casefold()
    if "while " in task or "for " in task:
        return _loop(row, task)
    if "def " in task:
        return _recursion(row, task)
    if re.search(r"подсет|маск|сет[ьи]|желі|ipv4", lower):
        return _hosts(row, lower)
    if "палитр" in lower:
        return _palette(row, lower)
    return _base(row, lower)

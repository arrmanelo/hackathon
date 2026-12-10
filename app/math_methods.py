"""Verified feedback for definite monomial integrals and logarithmic inequalities."""
import re
from fractions import Fraction

from app.leak import is_same_answer
from app.worked_methods import make


DIGITS = str.maketrans("₀₁₂₃₄₅₆₇₈₉₋−", "0123456789--")


def integral(row, text):
    match = re.search(r"∫\s*(-?\d{1,3})\s*\^\s*(-?\d{1,3})\s+(-?\d{1,3})?x\^(\d{1,2})\s*dx\b", text)
    if not match:
        return None
    lower, upper, coeff, exponent = match.groups()
    n = int(exponent)
    difference = int(coeff or 1) * (int(upper) ** (n + 1) - int(lower) ** (n + 1))
    if not is_same_answer(str(Fraction(difference, n + 1)), row["correct_answer"]):
        return None
    old_power = bool(n and difference and is_same_answer(str(Fraction(difference, n)), row["student_answer"]))
    return make(row, (
        "Твой результат получается при делении на прежний показатель степени." if old_power else "Проверь знаменатель первообразной и порядок подстановки пределов.",
        "Увеличь показатель при x на единицу и раздели коэффициент на новый показатель.",
        "Подставь верхний предел в первообразную. Вычти её значение на нижнем пределе.",
        "Если продифференцировать твою первообразную, получится ли подынтегральная функция?"), (
        "Сенің нәтижең бастапқы дәреже көрсеткішіне бөлгенде шығады." if old_power else "Алғашқы функцияның бөлімін және шектерді қою ретін тексер.",
        "x-тің дәреже көрсеткішін бірге арттыр. Коэффициентті жаңа көрсеткішке бөл.",
        "Алғашқы функцияның жоғарғы шектегі мәнінен төменгі шектегі мәнін азайт.",
        "Тапқан алғашқы функцияңның туындысы интеграл астындағы функцияға тең бе?"))


def logarithm(row, text):
    pattern = r"log(\d{1,2}(?:[,.]\d{1,3})?)\s*\(\s*x\s*(?:([+-])\s*(\d{1,3}))?\s*\)\s*>\s*(-?\d{1,2})(?![\d.,]\d|\d|\s*[+*/^-])"
    match = re.search(pattern, text)
    if not match:
        return None
    base, sign, shift, power = match.groups()
    base = Fraction(base.replace(",", "."))
    if not 0 < base < 1:
        return None
    left = int(shift or 0) * (1 if sign == "-" else -1)
    right = left + base ** int(power)
    def interval(value):
        return value.translate(DIGITS).replace(" ", "").replace(",", ".")
    expected = re.fullmatch(r"\(([-\d./]+);([-\d./]+)\)", interval(row["correct_answer"]))
    if not expected or not all(is_same_answer(v, str(bound)) for v, bound in zip(expected.groups(), (left, right))):
        return None
    pupil = re.fullmatch(r"\(([-\d./]+);\+?∞\)", interval(row["student_answer"]))
    wrong_direction = pupil and is_same_answer(pupil[1], str(right))
    return make(row, (
        "Выбран луч по другую сторону границы. При таком основании логарифм убывает." if wrong_direction else "Проверь направление неравенства и область определения логарифма.",
        "Сначала потребуй, чтобы выражение в скобках было положительным.",
        "Основание между нулём и единицей. Поэтому аргумент должен быть меньше основания в степени из правой части. Пересеки это условие с областью определения.",
        "Что произойдёт со знаком при переходе к аргументам, если основание станет больше единицы?"), (
        "Сен шекараның екінші жағындағы сәулені алғансың. Мұндай негізде логарифм кемиді." if wrong_direction else "Теңсіздік бағытын және логарифмнің анықталу облысын тексер.",
        "Алдымен жақша ішіндегі өрнектің оң болуын талап ет.",
        "Негіз нөл мен бірдің арасында, сондықтан аргумент негіздің оң жақта көрсетілген дәрежесінен кіші болуы керек. Осы шартты анықталу облысымен қиылыстыр.",
        "Негіз бірден үлкен болса, аргументтерді салыстырғанда теңсіздік белгісі қалай өзгереді?"))


def math_answer(row):
    text = row["task"].translate(DIGITS)
    if "∫" in text:
        return integral(row, text)
    if "log" in text:
        return logarithm(row, text)
    return None

"""Find a unique one-law calculation using named quantities, units and an independent key."""
import re
from fractions import Fraction

from app.verified_steps import explain, number

# Unit symbol, physical quantity and scale in the units used by the equations below.
UNITS = {
    "кдж":("work",1000), "дж":("work",1), "вт":("power",1), "квт":("power",1000),
    "с":("time",1), "мин":("time",60), "ч":("time",3600),
    "а":("current",1), "ма":("current",Fraction(1,1000)), "кл":("charge",1),
    "в":("voltage",1), "ом":("resistance",1), "н":("force",1),
    "кг":("mass",1), "г":("mass",Fraction(1,1000)), "м/с²":("acceleration",1),
    "м/с":("speed",1), "моль":("amount",1), "г/моль":("molar",Fraction(1,1000)),
}
WORDS = {
    "секунд": "с", "минут": "мин", "час": "ч", "ампер":"а", "кулон":"кл",
    "ватт":"вт", "ньютон":"н", "вольт":"в", "молях":"моль",
}
UNIT = "|".join(map(re.escape,sorted(UNITS,key=len,reverse=True))) + "|" + "|".join(word+r"\w*" for word in WORDS)
VALUE = re.compile(r"(?<![\w.,/-])(-?\d+(?:[.,]\d+)?)\s*("+UNIT+r")(?![\w/²])")
AS_UNIT = re.compile(r"(?<![\w/])("+UNIT+r")(?![\w/²])")


def unit_of(token):
    if token in UNITS:
        return UNITS[token]
    return UNITS[next(unit for prefix,unit in WORDS.items() if token.startswith(prefix))]


# a * b = c; inverse forms follow from the same relation.
LAWS = [
    ("power","time","work","P·t = A","мощност|қуат","работ|жұмыс"),
    ("current","time","charge","I·t = Q","заряд","заряд|ток"),
    ("current","resistance","voltage","I·R = U","ток|кернеу|напряжени|кедергі","резистор|сопротивлен|кедергі"),
    ("mass","acceleration","force","m·a = F","ускорен|үдеу|қорытқы күш|равнодейств","сил|күш"),
    ("amount","molar","mass","n·M = m","количеств\\w* веществ|зат мөлшер|моляр","моляр"),
]


def answer(row):
    if row["subject"] not in ("physics","chemistry"):
        return None
    text = row["task"].casefold().replace("ё","е").replace("−","-")
    if len(text)>1500 or re.search(r"кпд|пәк|потер|шығын|напротив|переменн|айнымалы|теплов|жылу|смесь|қоспа", text):
        return None
    hits = list(VALUE.finditer(text))
    if len(hits)!=2:
        return None
    quantities = {}
    for hit in hits:
        key,scale = unit_of(hit[2])
        value = number(hit[1])
        if key in quantities or value is None or value <= 0:
            return None
        quantities[key] = value*scale
    # A requested output unit must appear outside the given numerical quantities.
    tail = text[hits[-1].end():]
    outputs = [unit_of(m[1]) for m in AS_UNIT.finditer(tail) if m[1] not in ("в","с")]
    if len(outputs)!=1:
        return None
    target,scale = outputs[0]
    for a,b,c,formula,scope,condition in LAWS:
        if target not in (a,b,c) or set(quantities)!={a,b,c}-{target}:
            continue
        if not re.search(scope,text) or not re.search(condition,text):
            continue
        if target==c:
            result = quantities[a]*quantities[b]
            other = quantities[a]/quantities[b]
        else:
            divisor = b if target==a else a
            result = quantities[c]/quantities[divisor]
            other = quantities[c]*quantities[divisor]
        labels = {"power":("мощность","қуат"),"charge":("заряд","заряд"),"current":("силу тока","ток күші"),
                  "voltage":("напряжение","кернеу"),"acceleration":("ускорение","үдеу"),"force":("силу","күш"),
                  "work":("работу","жұмыс"),"resistance":("сопротивление","кедергі"),"amount":("количество вещества","зат мөлшері"),
                  "mass":("массу","масса"),"molar":("молярную массу","молярлық масса"),"time":("время","уақыт")}
        ru,kk=labels[target]
        return explain(row,result/scale,other/scale,(
            "Проверь единицы и то, какую величину нужно выразить из закона.",
            "Твоё число совпадает с результатом другой операции над данными. Сначала вырази искомую величину символами.",
            f"Запиши {formula} и подпиши данные у соответствующих букв. Вырази {ru} из этого равенства.",
            "Приведи величины к согласованным единицам, подставь их и переведи в запрошенную единицу.",
            "Если подставить полученное значение обратно в закон, восстановятся ли обе стороны с одинаковыми единицами?"),(
            "Өлшем бірліктерін және заңнан қай шаманы өрнектеу керегін тексер.",
            "Сенің саның деректермен басқа амал жасағанда шығады. Алдымен ізделетін шаманы әріппен өрнекте.",
            f"{formula} теңдігін жазып, берілген шамаларды тиісті әріптермен белгіле. Ізделетін шама — {kk}. Оны теңдіктен жеке шығар.",
            "Өлшем бірліктерін сәйкестендіріп, мәндерін қой. Нәтижені сұралған бірлікке келтір.",
            "Нәтижеңді бастапқы заңға қойғанда екі жақтың мәндері мен бірліктері бірдей бола ма?"))
    return None

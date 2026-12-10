"""Supply a candidate calculation only when a short expression reproduces the key."""
import re
from itertools import permutations

from app.verified_steps import number


def hint(row):
    task = row["task"]
    if row["subject"] not in ("physics","math","chemistry") or re.search(r"[\[\]^=²³%]|округл|дөңгелек",task):
        return None
    slots = list(re.finditer(r"(?<![\w/−-])\d+(?:[.,]\d+)?(?![\w/])",task))
    if len(slots) not in (2,3):
        return None
    key = number(row["correct_answer"])
    values = [number(m[0]) for m in slots]
    if key is None or key in values or None in values or min(values)<=0 or len(set(values)) != len(values):
        return None
    solutions = set()
    # Only established relationships. Enumerate roles; symmetric roles get one ordering.
    for ids in permutations(range(len(values))):
        a,b = (values[i] for i in ids[:2])
        x,y = ("ABC"[i] for i in ids[:2])
        if len(ids)==2:
            candidates = [(a-b,f"{x}−{y}"),(a/b,f"{x}/{y}")]
            if x < y:
                candidates += [(a*b,f"{x}·{y}"),(a+b,f"{x}+{y}"),(1/(1/a+1/b),f"1/(1/{x}+1/{y})")]
        else:
            c,z = values[ids[2]],"ABC"[ids[2]]
            candidates = [((a-b)*c,f"({x}−{y})·{z}"),((a-b)/c,f"({x}−{y})/{z}")]
            if x < y:
                candidates += [(a*b/c,f"{x}·{y}/{z}"),((a+b)/c,f"({x}+{y})/{z}")]
        solutions.update(formula for value,formula in candidates if value == key)
    if len(solutions)!=1:
        return None
    bindings = ", ".join(f"{k}={m[0]}" for k,m in zip("ABC",slots))
    formula = solutions.pop()
    if row["language"] == "kk":
        return (f"Тексеруге арналған ықтимал есеп: {bindings}; {formula}. Бұл сандық сәйкестік қана. "
                "Шамалар мен бірліктер шартқа сай келсе ғана қолдан. Әр қадамның мәнін түсіндір; нәтижені жазба.")
    return (f"Возможный расчёт для проверки: {bindings}; {formula}. Это только численное совпадение. "
            "Используй его, только если смысл величин и единицы подходят к вопросу. Объясни операции словами без результата.")

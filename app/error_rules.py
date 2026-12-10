import ipaddress
import math
import re

def magnitudes(task, unit):
    return [float(x.replace(",", ".")) for x in re.findall(r"(\d+(?:[.,]\d+)?)\s*" + unit, task)]


def hypothesis(row):
    task = row["task"].casefold()
    if row["subject"] == "physics":
        mass = magnitudes(task, r"кг\b")
        stiffness = magnitudes(task, r"н/м\b")
        if ("период" in task and len(mass) == len(stiffness) == 1
                and ("пружин" in task or "серіппе" in task) and min(mass + stiffness) > 0):
            ratio = math.sqrt(mass[0] / stiffness[0])
            return "period_inverted", 2 * math.pi * ratio, 2 * math.pi / ratio, .00501
        speed = magnitudes(task, r"м/с\b")
        if (len(mass) == 2 and len(speed) == 1 and min(mass) > 0
                and any(s in task for s in ("сцепля", "ілініс"))
                and any(s in task for s in ("неподвижн", "тыныштық"))):
            fraction = mass[0] / sum(mass)
            return "energy_not_conserved", speed[0] * fraction, speed[0] * math.sqrt(fraction), .00501
    if row["subject"] == "informatics":
        if any(s in task for s in ("узл", "компьютер", "түйін", "хост")):
            prefix = re.search(r"(?:\d{1,3}\.){3}\d{1,3}/(\d{1,2})\b", task)
            mask = re.search(r"\b(255(?:\.\d{1,3}){3})\b", task)
            try:
                bits = int(prefix[1]) if prefix else ipaddress.IPv4Network("0.0.0.0/"+mask[1]).prefixlen if mask else 32
            except ValueError:
                return None
            if 0 <= bits <= 30:
                total = 2 ** (32 - bits)
                return "subnet_reserved", total-2, total, 0
        array = re.search(r"\[(\d+(?:,\s*\d+)+)\]",task)
        if array and any(s in task for s in ("пузырьк", "көпіршік")) and any(s in task for s in ("возрастан", "өсу")):
            values = list(map(int,array[1].split(",")))
            inversions = sum(a>b for i,a in enumerate(values) for b in values[i+1:])
            return "swaps_worst_case", inversions, len(values)*(len(values)-1)//2, 0
    if row["subject"] == "math" and any(s in task for s in ("геометрическ","геометриялық")) and any(s in task for s in ("сумм","қосынды")):
        values = re.findall(r"(?<!\w)[-−]?\d+(?:[.,]\d+)?",task)
        if len(values)==3:
            first,ratio,count = (float(v.replace(",",".").replace("−","-")) for v in values)
            if count.is_integer() and 1 <= count <= 60 and abs(ratio)<=20:
                total = sum(first * ratio**i for i in range(int(count)))
                return "geometric_sum_terms", total, total+first * ratio**int(count), .000001
    return None


def predict(row):
    result = hypothesis(row)
    if result:
        code, reference, distractor, tolerance = result
        try:
            correct, student = (float(row[k].replace(",",".")) for k in ("correct_answer","student_answer"))
        except ValueError:
            return None
        if abs(reference-correct)<=tolerance and abs(student-correct)>2*tolerance and abs(student-distractor)<=tolerance:
            return code



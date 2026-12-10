import unittest

from app.computing13 import answer


def ask(task, key, student="?", language="ru"):
    return answer(dict(subject="informatics", task=task, correct_answer=str(key),
                       student_answer=str(student), language=language))


class ComputingTransferTests(unittest.TestCase):
    def test_scaled_nested_loop_and_counterexample(self):
        task = ("При m = 27 сколько раз выполнится hits += 1?\n"
                "hits = 0\nfor p in range(m):\n    t = 3\n    while t <= m:\n        hits += 1\n        t *= 3")
        self.assertIn("внешних проходов", ask(task, 81)["hint_steps"][-1])
        self.assertIsNone(ask(task, 80))
        self.assertIsNone(ask(task.replace("t = 3", "t = p"), 81))
        self.assertIsNone(ask(task.replace("    t = 3", "t = 3"), 81))

    def test_non_power_single_and_triangle(self):
        single = "n = 26 болғанда неше рет орындалады?\ncount=0\nk=1\nwhile k<n:\n    count += 1\n    k *= 3"
        hints = ask(single, 3, language="kk")["hint_steps"]
        self.assertIn("k < n", hints[0])
        tri = "Сколько раз при n = 7?\nz=0\nfor u in range(n):\n    for v in range(u,n):\n        z+=1"
        self.assertIn("сложи", ask(tri, 28)["hint_steps"][-1])
        self.assertIsNone(ask(tri.replace("range(u,n)", "range(u,n,2)"), 28))

    def test_recurrence_includes_root_and_distinct_shifts(self):
        task = "Код: def R(t): return 7 if t <= 2 else R(t-2) + R(t-3). Сколько вызовов при R(7)?"
        self.assertIn("T(k−2) + T(k−3)", ask(task, 9)["hint_steps"][-1])
        self.assertIsNone(ask(task + " Значения в кэше.", 9))
        self.assertIsNone(ask(task.replace("Сколько вызовов", "Каково возвращаемое значение"), 9))

    def test_ipv4_prefix_and_allowed_mask(self):
        self.assertIn("биты", ask("Сколько узлов допускает сеть 172.18.0.0/28?", 14)["hint_steps"][0])
        self.assertIn("префикса", ask("Маска 255.255.254.0. Сколько компьютеров подключить?", 510)["hint_steps"][0])
        self.assertIsNone(ask("Сколько узлов допускает сеть 172.18.0.0/31?", 2))
        self.assertIsNone(ask("Маска 255.0.254.0. Сколько компьютеров подключить?", 510))

    def test_palette_and_base_changes(self):
        task = "64×32 пиксельді кескін 5 түстен тұратын палитраны пайдаланады. Неше Кбайт?"
        self.assertIn("комбинациялар", ask(task, ".75", language="kk")["hint_steps"][0])
        self.assertIsNone(ask(task + " Әр жол бөлек тураланады.", ".75", language="kk"))
        self.assertIn("солдан оңға", ask("2B₁₆ санын ондық жүйеге аудар.", 43, language="kk")["hint_steps"][1])
        self.assertIn("основание", ask("Переведите 347₈ в десятичную систему.", 231)["hint_steps"][1])
        self.assertIsNone(ask("Переведите 083₈ в десятичную систему.", 67))

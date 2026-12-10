import csv
import unittest
from pathlib import Path

from app.checked_lessons import answer
from app.leak import leaks_answer


class CheckedLessonsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "diagnostics/v20/transfer.csv"
        with path.open(encoding="utf8") as stream:
            cls.rows = {row["id"]: row for row in csv.DictReader(stream)}

    def test_transfer_and_reference_mismatch(self):
        for key, row in self.rows.items():
            with self.subTest(key=key):
                result = answer(row)
                self.assertIsNotNone(result)
                fields = [result["diagnosis"], *result["hint_steps"], result["check_question"]]
                self.assertFalse(leaks_answer(" ".join(fields), row["correct_answer"]))
                self.assertIsNone(answer(dict(row, correct_answer="987654")))

    def test_unknown_cause_does_not_claim_specific_mistake(self):
        row = self.rows["A"]
        observed = answer(row)
        other = answer(dict(row, student_answer="99"))
        self.assertNotEqual(other["diagnosis"], observed["diagnosis"])
        self.assertEqual(other["hint_steps"], observed["hint_steps"])

    def test_incompatible_conditions(self):
        for key, old, new in [
            ("A","полностью погружён","частично погружён"),
            ("B","толық аяқталды","аяқталған жоқ"),
            ("C","отдельно","вместе"),
            ("D","екі есе көп","екіге артық"),
            ("E","Cu2+","Cu+"),
            ("F","равновероятно","с разными вероятностями"),
            ("G","6 биттік","3 биттік"),
            ("H","от 0 до 1","от 1 до 2"),
            ("I","моль MgO","г MgO"),
            ("J","включительно","без правой границы"),
        ]:
            row = self.rows[key]
            with self.subTest(key=key):
                self.assertIn(old, row["task"])
                self.assertIsNone(answer(dict(row, task=row["task"].replace(old, new))))

    def test_cache_and_pressure_changes(self):
        row = dict(subject="informatics", language="ru", correct_answer="7", student_answer="4",
                   task="F(0) сразу завершается. F(n) вызывает F(n−1) дважды. Сколько вызовов при F(2) без кеша, включая начальный и базовые?")
        self.assertIn("листьев", answer(row)["diagnosis"])
        self.assertIsNone(answer(dict(row, task=row["task"].replace("без кеша", "с кешем"))))
        row = dict(subject="physics", language="ru", correct_answer="3", student_answer="12",
                   task="Идеальный газ занимает 6 л. При неизменном количестве температуру увеличили в 2 раза, давление увеличили в 4 раза. Найди конечный объём.")
        self.assertIsNotNone(answer(row))
        self.assertIsNone(answer(dict(row, task=row["task"].replace("давление увеличили", "давление уменьшили"))))

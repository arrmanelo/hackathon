import csv
from pathlib import Path
import unittest

from app.constraint_lessons import answer
from app.leak import leaks_answer


class ConstraintsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "diagnostics/v21/transfer.csv"
        with path.open(encoding="utf8") as stream:
            cls.rows = {row["id"]: row for row in csv.DictReader(stream)}

    def test_both_languages_and_inconsistent_key(self):
        for row in self.rows.values():
            with self.subTest(row=row["id"]):
                lesson = answer(row)
                self.assertIsNotNone(lesson)
                text = " ".join([lesson["diagnosis"], *lesson["hint_steps"], lesson["check_question"]])
                self.assertFalse(leaks_answer(text, row["correct_answer"]))
                self.assertIsNone(answer(dict(row, correct_answer="9999")))

    def test_incompatible_constraints(self):
        for key, old, new in (
            ("A", "вещественных", "целочисленных"),
            ("A", "x+y=10", "x+y=10+x"),
            ("B", "ішкі", "сыртқы"),
            ("E", "верхней точке", "нижней точке"),
            ("C", "разбавили водой до", "добавили воды в количестве"),
        ):
            with self.subTest(key=key, new=new):
                row = self.rows[key]
                self.assertIsNone(answer(dict(row, task=row["task"].replace(old, new))))

    def test_specific_diagnosis_requires_matching_student_value(self):
        for key in ("A", "B", "C"):
            row = self.rows[key]
            self.assertNotEqual(answer(row)["diagnosis"], answer(dict(row, student_answer="99999"))["diagnosis"])

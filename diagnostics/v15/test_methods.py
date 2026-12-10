"""Independent examples for the narrow lesson routes. Run with python -m unittest discover -s diagnostics/v15."""
import unittest

from app.counting_motion import answer as counting
from app.mixtures_echo import answer as mixtures
from app.row_storage import answer as storage
from app.science_methods import composition


def row(subject, task, correct, student, lang="ru"):
    return dict(subject=subject, task=task, language=lang, correct_answer=correct, student_answer=student)


class LessonTests(unittest.TestCase):
    def test_formula_group_counts(self):
        self.assertEqual(composition("Fe₂(SO₄)₃"), {"Fe": 2, "S": 3, "O": 12})
        self.assertEqual(composition("Ca₃(PO₄)₂"), {"Ca": 3, "P": 2, "O": 8})
        for formula in ("Fe₂(SO₄", "Na()Cl", "2OH", "C0H2", "Ca)O"):
            self.assertEqual(composition(formula), {})

    def test_choose_one_of_pair(self):
        q = "Из 10 человек случайно выбирают 4. Какова вероятность, что попадёт ровно один из двух братьев?"
        self.assertIn("верный", counting(row("math", q, "8/15", "8/15"))["diagnosis"])
        self.assertNotIn("верный", counting(row("math", q, "8/15", "2/15"))["diagnosis"])
        self.assertIsNone(counting(row("math", q.replace("ровно один", "хотя бы один"), "2/3", "1")))

    def test_storage_requires_consistent_geometry(self):
        q = "У палитры 9 цветов. Строка содержит 5 пикселей. Дано 12 строк, каждую дополняют до целого байта. Сколько байтов занимает рисунок?"
        self.assertIn("округлить", storage(row("informatics", q, "36", "30"))["diagnosis"])
        self.assertIsNone(storage(row("informatics", q, "30", "36")))

    def test_echo_path_and_units(self):
        q = "Эхо пришло через 0,4 с и 0,8 с. Скорость 300 м/с. Каково расстояние между стенами?"
        self.assertIn("дважды", mixtures(row("physics", q, "180", "360"))["diagnosis"])
        self.assertIsNone(mixtures(row("physics", q + " Ответ в километрах.", "0.18", "0.36")))

    def test_isotope_inverse_problem_falls_through(self):
        q = "Средняя атомная масса известна. У двух изотопов разные массы. Найдите долю атомов тяжёлого изотопа."
        self.assertIsNone(mixtures(row("chemistry", q, "0.1", "0.9")))

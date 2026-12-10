import unittest

from app.math_methods import math_answer
from app.science_methods import chemistry, informatics


def exercise(task, correct, student, language="ru"):
    return dict(task=task, correct_answer=correct, student_answer=student, language=language)


class VerifiedMethodsTests(unittest.TestCase):
    def test_integral_uses_lower_bound_and_checks_the_error(self):
        row = exercise("Вычисли ∫₁^3 3x^2 dx.", "26", "39")
        self.assertIn("прежний", math_answer(row)["diagnosis"])
        row["student_answer"] = "8"
        self.assertNotIn("прежний", math_answer(row)["diagnosis"])
        row["correct_answer"] = "27"
        self.assertIsNone(math_answer(row))

    def test_non_monomial(self):
        self.assertIsNone(math_answer(exercise("∫₀^2 3x^2 + x dx", "10", "12")))

    def test_log_with_another_base_and_shift(self):
        row = exercise("Реши log₀,₂(x + 3) > −2.", "(−3;22)", "(22; +∞)")
        self.assertIn("луч", math_answer(row)["diagnosis"])
        row["student_answer"] = row["correct_answer"]
        self.assertEqual("Ответ верный.", math_answer(row)["diagnosis"])
        row["task"] = "Реши log₂(x + 3) > −2."
        self.assertIsNone(math_answer(row))

    def test_wrong_interval_rejected(self):
        self.assertIsNone(math_answer(exercise("log₀,₅(x) > −2.", "(0;8)", "(0;4)")))

    def test_hess_new_fuel(self):
        row = exercise("Энтальпии образования известны. Сколько теплоты выделится при полном сгорании C₄H₁₀?", "357", "189")
        hint = chemistry(row)["hint_steps"][0]
        self.assertIn("4 моль CO₂", hint)
        self.assertIn("5 моль H₂O", hint)

    def test_implication_hypothesis_only_if_supported(self):
        row = exercise("Сколько строк таблицы истинности (X → Z) → T имеют значение «истина»?", "5", "1")
        self.assertIn("обеих стрелок", informatics(row)["diagnosis"])
        row["student_answer"] = "4"
        self.assertNotIn("обеих стрелок", informatics(row)["diagnosis"])

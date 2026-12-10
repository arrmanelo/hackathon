import unittest

from app.quantity_feedback import answer


class QuantityTests(unittest.TestCase):
    def test_reciprocal_with_millilitres(self):
        row = dict(subject="chemistry", language="ru", task="В 200 мл раствора 0,5 моль соли. Найди молярную концентрацию в моль/л.",
                   correct_answer="2.5", student_answer="0.4")
        self.assertIn("литры на моль", answer(row)["diagnosis"])
        row["correct_answer"] = "2"
        self.assertIsNone(answer(row))

    def test_square_does_not_apply_to_rectangle_or_two_changes(self):
        row = dict(subject="math", language="ru", correct_answer="21", student_answer="20",
                   task="Сторону прямоугольника увеличили на 10%. На сколько процентов выросла площадь?")
        self.assertIsNone(answer(row))
        row["task"] = "Сторону квадрата увеличили на 10%, затем на 10%. На сколько процентов выросла площадь?"
        self.assertIsNone(answer(row))

    def test_unexplained_number_gets_no_specific_diagnosis(self):
        row = dict(subject="informatics", language="ru", task="За 7 секунд канал передаёт по 9 байт в секунду. Сколько бит передано?",
                   correct_answer="504", student_answer="77")
        self.assertIn("Проверь единицу", answer(row)["diagnosis"])
        row["task"] += " Из них 4 байта служебные."
        self.assertIsNone(answer(row))

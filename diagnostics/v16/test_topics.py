import unittest

from app.topic_steps import answer


class TopicTests(unittest.TestCase):
    def test_related_questions_with_different_operations(self):
        for subject, task in [
            ("math", "Билеты выбирают с возвращением. Какова вероятность хотя бы одного выигрыша?"),
            ("informatics", "При устойчивой сортировке по убыванию ключа найди позицию строки."),
            ("physics", "Резистор заменили, оба резистора соединены последовательно. Найди отношение токов."),
            ("chemistry", "Из раствора соли выпарили воду. Определи массовую долю."),
        ]:
            with self.subTest(task=task):
                self.assertIsNone(answer(dict(task=task, subject=subject, language="ru", correct_answer="7", student_answer="6")))

    def test_distinguishes_confirmed_error_from_unrelated_input(self):
        row = dict(subject="math", language="ru", task="Вершины прямоугольника лежат на окружности. Диаметр 25 см, сторона 7 см. Найди площадь.", correct_answer="168")
        self.assertIn("умножении", answer(dict(row,student_answer="175"))["diagnosis"])
        self.assertNotIn("умножении", answer(dict(row,student_answer="300"))["diagnosis"])
        self.assertIn("верный", answer(dict(row,student_answer="168"))["diagnosis"])

    def test_nonzero_thermal_loss(self):
        row = dict(subject="physics", language="ru", task="Масса льда при 0 °C равна 0,5 кг. Нагреватель потребил 300 кДж при КПД 60%. Теплота плавления 320 кДж/кг, теплоёмкость воды 4 кДж/(кг·°C). Найди конечную температуру.",correct_answer="10",student_answer="70")
        self.assertIn("потери",answer(row)["diagnosis"])

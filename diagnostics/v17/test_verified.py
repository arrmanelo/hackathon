import unittest
from app.verified_steps import answer
from app.unit_relations import answer as unit_relation


class VerifiedTests(unittest.TestCase):
    def test_rearranges_law_for_different_unknowns(self):
        base = dict(subject="physics", language="ru", student_answer="500")
        self.assertIsNotNone(unit_relation(dict(base, task="Работа равна 18 кДж за 20 с. Найди среднюю мощность в ваттах.", correct_answer="900")))
        self.assertIsNotNone(unit_relation(dict(base, task="Мощность 50 Вт, работа 15 кДж. Найди время в минутах.", correct_answer="5")))
        self.assertIsNone(unit_relation(dict(base, task="Работа равна 18 кДж за 20 с при неизвестном КПД. Найди мощность в ваттах.", correct_answer="900")))
        self.assertIsNone(unit_relation(dict(base, task="Работа равна 18 кДж за 20 с. Найди среднюю мощность в ваттах.", correct_answer="0.9")))
    def test_boundary_uses_origin_and_edge(self):
        base = dict(subject="informatics", language="ru", student_answer="4",
                    task="В отсортированном массиве [0, 1, 2, 2, 2, 5, 6] найти последний индекс числа 2. Нумерация с единицы.")
        self.assertIsNotNone(answer(dict(base, correct_answer="5")))
        self.assertIsNone(answer(dict(base, correct_answer="4")))
        self.assertIsNone(answer(dict(base, correct_answer="5", task=base["task"].split("Нумерация")[0])))

    def test_exact_units_and_unexplained_mistake(self):
        base = dict(subject="physics",language="ru",correct_answer="800",
                    task="Пустая банка весит 100 г. Полная банка весит 1,5 кг. Половину содержимого убрали. Какова её масса в граммах?")
        self.assertIn("Твоё число", answer(dict(base,student_answer="750"))["diagnosis"])
        self.assertNotIn("Твоё число", answer(dict(base,student_answer="720"))["diagnosis"])

    def test_shares_require_a_remainder(self):
        row = dict(subject="math",language="ru",correct_answer="3/8",student_answer="1/2")
        self.assertIsNone(answer(dict(row,task="Четверть участников читает, половина играет. Какова доля остальных?")))
        self.assertIsNone(answer(dict(row,task="Четверть участников читает, среди остальных половина играет. Какова доля играющих?", correct_answer="1/2")))

    def test_oxygen_must_be_in_excess(self):
        row = dict(language="ru",subject="chemistry",correct_answer="1",student_answer="2",
                   task="Для получения воды берут 9 г водорода и 2 г кислорода. Сколько кислорода осталось?")
        self.assertIsNone(answer(row))

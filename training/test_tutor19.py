import unittest

from app.mathcs14 import answer as discrete
from app.probability import answer as probability


class TutorMethods(unittest.TestCase):
    def test_graph_weights_in_parentheses(self):
        edges = "Ориентированный граф: X->Y (8), Z->X (1), Z->Y (2), X->Q (3), Q->Y (1). "
        task = edges + "Найди длину кратчайшего пути X->Y."
        row = dict(subject="informatics", task=task, correct_answer="4", student_answer="8", language="ru")
        self.assertIn("совпадает", discrete(row)["diagnosis"])
        self.assertIsNone(discrete(dict(row, correct_answer="3")))

    def test_hamming_keeps_leading_zeroes(self):
        row = dict(subject="informatics", language="kk", correct_answer="2", student_answer="5",
                   task="0010 және 0111 сөздерінің Хэмминг қашықтығы қандай?")
        self.assertIn("XOR", discrete(row)["diagnosis"])
        self.assertIsNone(discrete(dict(row, task=row["task"].replace("0010", "010"))))
        self.assertIsNone(discrete(dict(row, correct_answer="3")))

    def test_independent_devices(self):
        row = dict(subject="math", language="ru", correct_answer="27/64", student_answer="9/64",
                   task="Есть 3 датчика. Каждый независимо срабатывает с вероятностью 25%. Какова вероятность, что сработал ровно один?")
        self.assertIn("заранее выбран", probability(row)["diagnosis"])
        self.assertIsNone(probability(dict(row, task=row["task"].replace("независимо", "не независимо"))))
        self.assertIsNone(probability(dict(row, correct_answer="1/2")))

    def test_binomial_orders(self):
        row = dict(subject="math", language="kk", correct_answer="0,375", student_answer="0,125",
                   task="Сәттілік ықтималдығы 1/2. 3 тәуелсіз сынақта дәл 2 рет сәттілік болу ықтималдығын тап. Мыңдыққа дейін дөңгелекте.")
        self.assertIn("бір ғана", probability(row)["diagnosis"])
        self.assertIsNone(probability(dict(row, correct_answer="1/8")))

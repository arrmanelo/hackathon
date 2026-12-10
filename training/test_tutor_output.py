import unittest

from app.probability import answer
from app.tutor import TutorAnswer, complete_filtered_answer, remove_leaks


class TutorOutputTests(unittest.TestCase):
    def test_removed_leak_does_not_remove_the_self_check(self):
        row = dict(subject="informatics", language="kk", correct_answer="17", student_answer="20", task="Цикл")
        original = TutorAnswer("Күйді тексер.", ["Бастапқы күйді жаз.", "17"], "17 ме?")
        final = complete_filtered_answer(remove_leaks(original, row), row)
        self.assertEqual(final.hint_steps[0], "Бастапқы күйді жаз.")
        self.assertEqual(len(final.hint_steps), 2)
        self.assertTrue(final.check_question.endswith("?"))
        self.assertNotIn("17", final.text())

    def test_preserves_complete_explanation(self):
        ans = TutorAnswer("x", ["a", "b"], "q?")
        self.assertIs(complete_filtered_answer(ans, {}), ans)

    def test_dependent_failures_are_not_treated_as_independent(self):
        r = dict(subject="math", language="ru", correct_answer="4/9", student_answer="2/3",
                 task="Отказы двух узлов зависимы. Известно, что один отказал. Какова вероятность?")
        self.assertIsNone(answer(r))

    def test_each_possible_box_is_reweighted(self):
        row = dict(subject="math", language="ru", task="Выбрана коробка. Берут без возврата. Какова вероятность?",
                   correct_answer="4/9", student_answer="2/3")
        self.assertIn("вероятность выбора коробки", answer(row)["hint_steps"][0])

    def test_drawing_from_a_known_box_does_not_introduce_a_hidden_choice(self):
        row = dict(subject="math", language="ru", task="В урне шары. Выбирают шар без возврата. Какова вероятность?",
                   correct_answer="1/9", student_answer="1/3")
        self.assertIsNone(answer(row))

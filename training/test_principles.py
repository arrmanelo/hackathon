import unittest
from app.principles import grounded_answer


class PrincipleTests(unittest.TestCase):
    def test_echo_paraphrase_and_new_numbers(self):
        row = dict(language="ru", subject="physics", task="Через 1,2 с услышали эхо от преграды. Как определить расстояние?",
                   correct_answer="204",student_answer="408")
        answer = grounded_answer(row)
        self.assertIn("обратно", " ".join(answer["hint_steps"]))
        self.assertNotIn("204", str(answer))

    def test_priority_queue_abstains(self):
        row = dict(language="ru",subject="informatics",task="Кто первым выйдет из очереди с приоритетом?",
                   correct_answer="X",student_answer="Y")
        self.assertIsNone(grounded_answer(row))

    def test_stack_in_kazakh(self):
        row = dict(language="kk",subject="informatics",task="Стекке екі элемент push арқылы қосылды. Төбесін қалай табуға болады?",
                   correct_answer="R",student_answer="S")
        answer = grounded_answer(row)
        self.assertIn("LIFO", " ".join(answer["hint_steps"]))
        self.assertGreaterEqual(len(answer["hint_steps"]),2)

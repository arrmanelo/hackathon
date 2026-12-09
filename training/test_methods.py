import json
import unittest
from unittest.mock import Mock

from app.tutor import LlamaCppBackend


class MethodTests(unittest.TestCase):
    def setUp(self):
        self.backend = LlamaCppBackend.__new__(LlamaCppBackend)
        self.backend.requests = Mock()
        self.backend.url = "http://test.invalid"
        self.backend.max_tokens = 256
        self.row = dict(language="ru", subject="physics",
                        task="У собирающей линзы известно фокусное расстояние. На каком расстоянии получится изображение?",
                        correct_answer="19", student_answer="19")
        self.backend.requests.post.return_value.json.return_value = {
            "choices": [{"message": {"content": '"B"'}}]}

    def test_correct_answer_is_acknowledged_for_either_model_choice(self):
        for choice in ('"A"', '"B"'):
            self.backend.requests.post.return_value.json.return_value["choices"][0]["message"]["content"] = choice
            answer = json.loads(self.backend.generate(self.row, []))
            self.assertEqual(answer["diagnosis"], "Ответ верный.")
            self.assertEqual(len(answer["hint_steps"]), 2)
            self.assertIn("?", answer["check_question"])

    def test_new_unknown_falls_back_to_model(self):
        self.row["task"] = "Найди оптическую силу собирающей линзы."
        self.backend.generate(self.row, [])
        payload = self.backend.requests.post.call_args.kwargs["json"]
        self.assertEqual(payload["response_format"]["json_schema"]["name"], "tutor_answer")

    def test_guarded_card_falls_back_to_model(self):
        self.row.update(correct_answer="1", student_answer="19")
        self.backend.generate(self.row, [])
        payload = self.backend.requests.post.call_args.kwargs["json"]
        self.assertEqual(payload["response_format"]["json_schema"]["name"], "tutor_answer")

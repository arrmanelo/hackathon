import unittest
import json
from unittest.mock import Mock, patch

from app.computing13 import answer as computing
from app.quantitative13 import answer as quantitative
from app.tutor import LlamaCppBackend


class RecoveryTests(unittest.TestCase):
    def test_retries_when_filter_removes_diagnosis_and_keeps_first_if_retry_breaks(self):
        row = dict(subject="math", language="ru", task="Объясни свой способ.",
                   correct_answer="73", student_answer="91")
        initial = dict(diagnosis="Ответ равен 73.", hint_steps=["Запиши условие.", "Проверь переход."],
                       check_question="Как проверить переход?")
        good = dict(initial, diagnosis="Сверь последний переход с условием.")
        for revised, expected in [(json.dumps(good), json.dumps(good)), ("{}", json.dumps(initial))]:
            backend = object.__new__(LlamaCppBackend)
            backend.url, backend.max_tokens, backend.requests = "local", 256, Mock()
            responses = [Mock(), Mock()]
            for response, text in zip(responses, [json.dumps(initial), revised]):
                response.json.return_value = {"choices": [{"message": {"content": text}}]}
            backend.requests.post.side_effect = responses
            self.assertEqual(backend.generate(row, []), expected)
            self.assertEqual(backend.requests.post.call_count, 2)

    def test_palette_color_count_without_case_ending(self):
        row = dict(subject="informatics", language="kk", task="Палитрада 17 түс бар. 128×64 пиксель. Көлемі неше КиБ?", student_answer="4", correct_answer="5")
        self.assertIn("бит", computing(row)["hint_steps"][0])

    def test_integrand_with_spelled_out_limits(self):
        row = dict(subject="math", language="kk", task="Интегралды тап: 1-ден 3-ке дейінгі x·exp(−3x) функциясы.", correct_answer="0,022", student_answer="0")
        self.assertIn("u=x",quantitative(row)["hint_steps"][0])
        row["task"] = row["task"].replace("exp(−3x)", "exp(−3x)+cos(x)")
        self.assertIsNone(quantitative(row))

    def test_retries_incomplete_generation_once(self):
        row = dict(subject="math", language="ru", task="Из каких предположений следует оценка дисперсии?",
                   correct_answer="несмещённость", student_answer="линейность")
        first, second = Mock(), Mock()
        first.json.return_value = {"choices":[{"message":{"content":'{"diagnosis":'}}]}
        complete = '{"diagnosis":"d","hint_steps":["a","b"],"check_question":"q?"}'
        second.json.return_value = {"choices":[{"message":{"content":complete}}]}
        backend = object.__new__(LlamaCppBackend)
        backend.url, backend.max_tokens, backend.requests = "local", 256, Mock()
        backend.requests.post.side_effect = [first, second]
        with patch.dict("os.environ", {"METHOD_HINT":"0"}):
            self.assertEqual(backend.generate(row, []), complete)
        self.assertEqual(backend.requests.post.call_count, 2)

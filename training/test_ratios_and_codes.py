import csv
import unittest
from pathlib import Path

from app.checked_lessons import answer
from app.ratios_and_codes import mean_speed, symbol_width
from app.directed_methods import concentration_after_time


class RatiosAndCodes(unittest.TestCase):
    def test_variants(self):
        folder = Path(__file__).resolve().parents[1] / "diagnostics/v24"
        for name in ("review", "transfer", "final"):
            with (folder / (name + ".csv")).open(encoding="utf8") as stream:
                for row in csv.DictReader(stream):
                    with self.subTest(case=row["id"]):
                        result = answer(row)
                        self.assertEqual(len(result["hint_steps"]), 2)
                        self.assertTrue(result["check_question"].endswith("?"))
                        self.assertIsNone(answer(dict(row, correct_answer="999999")))

    def test_equal_time_or_stops(self):
        self.assertIsNone(mean_speed({}, "два равных по времени участка со скоростями 30 и 60 км/ч. средняя скорость?"))
        self.assertIsNone(mean_speed({}, "два равных по длине участка со скоростями 30 и 60 км/ч. средняя скорость с остановкой?"))

    def test_bytes_are_a_different_quantity(self):
        self.assertIsNone(symbol_width({}, "алфавит содержит 33 символа. двоичный код одинаковой длины. минимальное число байтов для хранения бит?"))

    def test_exponential_concentration(self):
        task = "реакция первого порядка, k = 0,01 мин⁻¹. начальная концентрация 2 моль/л. найдите концентрацию через 30 мин. округлите до сотых."
        row = dict(language="ru",correct_answer="1,48",student_answer="1,40")
        result = concentration_after_time(row,task)
        self.assertIn("линейном",result["diagnosis"])
        self.assertIsNone(concentration_after_time(row,task.replace("30 мин","30 часов")))

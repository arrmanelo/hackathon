import csv
import unittest
from pathlib import Path

from app.checked_lessons import answer
from app.physical_quantities import diffraction, subnet


class QuantityLessons(unittest.TestCase):
    def test_transfer_and_inconsistent_reference(self):
        source = Path(__file__).resolve().parents[1] / "diagnostics/v22/transfer.csv"
        with source.open(encoding="utf8") as stream:
            for row in csv.DictReader(stream):
                with self.subTest(case=row["id"]):
                    result = answer(row)
                    self.assertGreaterEqual(len(result["hint_steps"]), 2)
                    self.assertTrue(result["check_question"].endswith("?"))
                    self.assertIsNone(answer(dict(row, correct_answer="-987654")))

    def test_impossible_order_and_small_subnet(self):
        self.assertIsNone(diffraction({}, "свет падает нормально. период решетки равен 3 длинам волн. синус угла максимума порядка 4?"))
        self.assertIsNone(subnet({}, "ipv4 /28 разделили на 8 равных подсетей. broadcast зарезервирован. сколько адресов хостов?"))

import csv
import unittest
from pathlib import Path

from app.checked_lessons import answer
from app.directed_methods import decay_loss, photoelectron, reverse_equilibrium


class DirectedMethods(unittest.TestCase):
    def test_variants(self):
        path = Path(__file__).resolve().parents[1] / "diagnostics/v23/variants.csv"
        with path.open(encoding="utf8") as f:
            for row in csv.DictReader(f):
                with self.subTest(row=row["id"]):
                    self.assertGreaterEqual(len(answer(row)["hint_steps"]), 2)
                    self.assertIsNone(answer(dict(row, correct_answer="999999")))

    def test_abstain_if_requested_quantity_changes(self):
        self.assertIsNone(decay_loss({}, "источник имел активность 40 бк. период полураспада 1 ч. сколько бк останется за 2 ч?"))
        self.assertIsNone(photoelectron({}, "энергия фотона 12 эв, работа выхода 7 эв. электрон прошел тормозящую разность 2 в. конечная энергия?"))
        self.assertIsNone(reverse_equilibrium({}, "найдите kc прямой реакции по концентрациям."))

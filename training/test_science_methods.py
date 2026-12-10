import unittest

from app.science_methods import chemistry, informatics


class ScienceMethodsTests(unittest.TestCase):
    def test_particles_distinguish_reversed_ratio(self):
        row = dict(language="ru",task="Сколько молекул в 9 г воды (H₂O)? Запишите коэффициент при 10²³ (N_A = 6,02·10²³).",
                   student_answer="12,04", correct_answer="3,01")
        self.assertIn("M/m",chemistry(row)["diagnosis"])
        row["student_answer"]="0,5"
        self.assertNotIn("M/m",chemistry(row)["diagnosis"])
        row["correct_answer"]="0,301"
        self.assertIsNone(chemistry(row))

    def test_atoms_and_molecules_are_distinct(self):
        row=dict(language="kk",task="18 г судың (H₂O) құрамында неше атом бар? N_A = 6,02·10²³.",
                 student_answer="6,02",correct_answer="18,06")
        self.assertIsNone(chemistry(row))

    def test_bits_and_leading_zeroes(self):
        row=dict(language="ru",task="Запиши −19 в 7-битном дополнительном коде.",
                 correct_answer="1101101",student_answer="1101100")
        self.assertIn("обратным кодом",informatics(row)["diagnosis"])
        row["task"]="Запиши −19 в 4-битном дополнительном коде."
        self.assertIsNone(informatics(row))

    def test_implication_on_new_expression(self):
        row=dict(language="kk",task="(X → Y) ∧ Z өрнегінің ақиқат кестесіндегі ақиқат жолдарды қалай санаймыз?",
                 correct_answer="3",student_answer="1")
        answer=informatics(row)
        self.assertIn("салдар жалған",answer["diagnosis"])
        self.assertNotIn("3",str(answer))

    def test_mass_fraction_and_thermal_effect(self):
        fraction=dict(language="ru",task="Какова массовая доля Al в Al₂O₃ в процентах? M = 102 г/моль.",
                      student_answer="26,5",correct_answer="52,9")
        self.assertIn("число его атомов",chemistry(fraction)["hint_steps"][0])
        heat=dict(language="kk",task="Түзілу энтальпиялары белгілі. Бутан толық жанғанда қанша жылу бөлінеді?",
                  student_answer="77",correct_answer="199")
        self.assertIn("коэффициентіне",chemistry(heat)["hint_steps"][0])

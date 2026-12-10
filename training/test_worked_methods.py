import unittest

from app.worked_methods import worked_answer


def try_task(task, target, student, subject="math", language="ru"):
    return worked_answer(dict(task=task, correct_answer=target, student_answer=student,
                              subject=subject, language=language))


class WorkedMethodsTests(unittest.TestCase):
    def test_includes_both_endpoints(self):
        a = try_task("На отрезке [−2π; π] сколько корней имеет sin(5x) = 0?", "16", "14")
        self.assertIn("πn/5", a["hint_steps"][0])
        self.assertIn("внутренних", a["diagnosis"])
        self.assertNotIn("16", str(a))

    def test_wrong_endpoint_diagnosis_requires_evidence(self):
        a = try_task("Қанша түбір бар: sin(7x)=0, [0; 2π]?", "15", "9", language="kk")
        self.assertNotIn("ішкі", a["diagnosis"])
        self.assertIn("бүтін", a["hint_steps"][0])

    def test_unsupported_forms_abstain(self):
        self.assertIsNone(try_task("Сколько корней sin(2x)=1 на отрезке [0; π]?", "1", "0"))
        self.assertIsNone(try_task("Сколько корней sin(2x)=0 на интервале (0; π)?", "1", "3"))
        self.assertIsNone(try_task("Найди lim (x→0) sin(5x) / (8x).", "3/8","1"))

    def test_new_coefficients(self):
        a = try_task("Есепте: lim (x→0) tg(11x) / (9x).", "11/9", "1", language="kk")
        self.assertIn("t = 11x", a["hint_steps"][0])
        self.assertNotIn("11/9",str(a))

    def test_mixed_circuit(self):
        a = try_task("Найди общее сопротивление: 3 Ом и 6 Ом параллельно, 8 Ом последовательно.",
                     "10","17",subject="physics")
        self.assertIn("Rа·Rб/(Rа+Rб)", a["hint_steps"][0])
        self.assertIsNone(try_task("Найди общее сопротивление: 3 Ом и 6 Ом последовательно, 8 Ом параллельно.",
                                   "4,24","17",subject="physics"))

    def test_chemistry_in_both_languages(self):
        a = try_task("A + B ⇌ AB. Найди Kc по равновесным концентрациям.", "2.4","0.3",subject="chemistry")
        self.assertIn("степень", a["hint_steps"][1])
        a = try_task("Mg + S → MgS. 24 г Mg және 16 г S алынды. Қандай масса түзіледі?",
                     "28","56",subject="chemistry",language="kk")
        self.assertIn("n = m/M", a["hint_steps"][0])

    def test_acid_is_selected_by_formula_and_dilution(self):
        a = try_task("Ерітіндідегі HCl концентрациясы 0,04 моль/л. 20 есе сұйылтты. pH тап (диссоциация толық).",
                     "2,70","1,40",subject="chemistry",language="kk")
        self.assertIn("HCl", a["hint_steps"][1])
        self.assertNotIn("күкірт",str(a))
        self.assertIsNone(try_task("Концентрация H₂SO₄ 0,003 моль/л. Найдите pH при неполной диссоциации.",
                                  "2,22","3",subject="chemistry"))

import unittest

from app.electrochemistry import answer


def problem(task, lang="ru"):
    return dict(task=task, subject="chemistry", language=lang, student_answer="7", correct_answer="0.39")


class FaradayTests(unittest.TestCase):
    def test_active_metal_requires_conditional_assumption(self):
        ans = answer(problem("Масса магния на катоде при пропускании тока через раствор соли. F = 96500."))
        self.assertIn("водород", ans["hint_steps"][0])
        self.assertIn("на z", ans["hint_steps"][-1])

    def test_melt_and_copper_do_not_inherit_water_warning(self):
        for medium in ("расплав соли магния", "раствор соли меди"):
            ans = answer(problem(f"Какова масса металла на катоде по закону Фарадея: {medium}?"))
            self.assertNotIn("водород", " ".join(ans["hint_steps"]))

    def test_kk_and_other_target(self):
        ans = answer(problem("Күміс ерітіндісінде катодта бөлінген металдың массасы қандай? F = 96500.", "kk"))
        self.assertIn("секунд", ans["hint_steps"][1])
        self.assertIsNone(answer(problem("Сколько газа было на аноде? Расчёт по Фарадею.")))

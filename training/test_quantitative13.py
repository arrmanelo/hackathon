import unittest

from app.quantitative13 import answer


class QuantitativeTests(unittest.TestCase):
    def test_only_celsius_uses_the_temperature_offset(self):
        template = "Найдите давление идеального газа по объёму, числу молей и температуре {}."
        cold = self.response("physics", template.format("18 °C"), "ru")
        absolute = self.response("physics", template.format("290 K"), "ru")
        self.assertIn("273,15", " ".join(cold["hint_steps"]))
        self.assertNotIn("273", " ".join(absolute["hint_steps"]))

    def response(self, subject, task, language, correct=False):
        return answer(dict(subject=subject, task=task, language=language,
                           correct_answer="7.125", student_answer="7,125" if correct else "13"))

    def test_single_isotope_and_confirmation_in_both_languages(self):
        samples = [
            ("ru", "Период полураспада известен. Сколько ядер останется через три недели?", "оставшихся"),
            ("kk", "Жартылай ыдырау периоды берілген. Бір тәулікте ыдыраған ядролардың санын тап.", "қалдық"),
        ]
        for lang, text, needle in samples:
            result = self.response("physics", text, lang, True)
            self.assertIn(needle, " ".join(result["hint_steps"]))
            self.assertEqual(result["diagnosis"], {"ru": "Ответ верный.", "kk": "Жауабың дұрыс."}[lang])
        self.assertIsNone(self.response("physics", "Сколько ядер у второго образца? Сравните периоды полураспада.", "ru"))

    def test_both_languages_for_each_method(self):
        samples = [
            ("math", "Вычисли ∫₁³ x exp(-7x) dx.", "ru", "u=x"),
            ("math", "Есепте: ∫₁³ x·e^(4x) dx.", "kk", "u=x"),
            ("math", "Скрининг отрицательный. Известны доли здоровых и больных. Какова вероятность болезни после теста?", "ru", "сумму обоих"),
            ("math", "Тест нәтижесі теріс. Сау адамдар мен науқастардың үлестері белгілі. Ауру болуының ықтималдығы қандай?", "kk", "екі салмақ"),
            ("physics", "Объём, масса и температура идеального газа известны. Определите давление.", "ru", "p=nRT/V"),
            ("physics", "Идеал газ: көлемі мен зат мөлшері моль арқылы берілген. Қысымды есепте.", "kk", "p=nRT/V"),
        ]
        for subject, task, lang, needle in samples:
            with self.subTest(task=task):
                result = self.response(subject, task, lang)
                self.assertIn(needle, " ".join(result["hint_steps"]))
                self.assertTrue(result["check_question"].endswith("?"))
                self.assertNotIn("7.125", str(result))

    def test_distinguish_nearby_families(self):
        examples = [
            ("math", "Интеграл ∫ x·e^(x²) dx."),
            ("math", "Интеграл ∫ x·e^(0.0x) dx."),
            ("math", "Интеграл ∫ x²·e^(2x) dx."),
            ("physics", "Каков объём идеального газа, если известно давление, температура и число молей?"),
            ("physics", "Определи парциальное давление смеси идеальных газов, если известны объём и число молей."),
            ("math", "Два теста сделали повторно. Какова вероятность болезни, если ложноположительные результаты связаны?"),
            ("chemistry", "Моль идеального газа имеет данный объём. Найдите давление."),
        ]
        for subject, task in examples:
            with self.subTest(task=task):
                self.assertIsNone(self.response(subject, task, "ru"))

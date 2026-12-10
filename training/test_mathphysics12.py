import unittest

from app.mathphysics12 import METHODS, answer


class MultiStageTests(unittest.TestCase):
    def test_every_method_has_two_steps_and_question(self):
        for methods in METHODS.values():
            for _, ru, kk in methods:
                for fields in (ru, kk):
                    self.assertEqual(len(fields), 4)
                    self.assertTrue(fields[-1].endswith("?"))

    def example(self, subject, task, lang="ru", correct="83", student="80"):
        return answer(dict(subject=subject, task=task, language=lang,
                           correct_answer=correct, student_answer=student))

    def test_collision_on_unseen_cart_example(self):
        row = self.example("physics", "Тележки сцепились и вместе сжимают пружину. Каков путь до остановки?")
        self.assertIn("импульс", row["hint_steps"][0])
        self.assertIn("общей массы", row["hint_steps"][1])

    def test_doppler_in_kazakh(self):
        row = self.example("physics", "Бақылаушы қозғалса және дыбыс көзі алыстаса, естілген жиілік қандай?", "kk")
        self.assertIn("толқын ұзындығы", row["hint_steps"][0])

    def test_distinguish_curve_area_and_solid(self):
        row = self.example("math", "Найдите площадь между кривой и осью Ox на отрезке.")
        self.assertIn("модули", row["hint_steps"][1])
        row = self.example("math", "Тело вращения вокруг Ox: определите объём по сечениям.")
        self.assertIn("площади", row["hint_steps"][1])

    def test_wrong_subject_and_uncertain_inputs(self):
        self.assertIsNone(self.example("math", "Звук, источник и наблюдатель. Найди частоту."))
        self.assertIsNone(self.example("physics", "Только источник света. Какова частота?"))

    def test_correct_keeps_confirmation_and_leak_check(self):
        row = self.example("math", "Найди расстояние от центра окружности до прямой.", correct="83", student="83")
        self.assertEqual(row["diagnosis"], "Ответ верный.")
        self.assertNotIn("83", str(row))

    def test_complete_inelastic_collision_in_both_languages(self):
        ru = self.example("physics", "Две вагонетки сцепились. Какова их общая скорость после удара?")
        kk = self.example("physics", "Екі дене соқтығысып, жабысып қалды. Соңғы энергиясын тап.", "kk")
        self.assertIn("внешний импульс", ru["hint_steps"][0])
        self.assertIn("ішкі энергия", kk["hint_steps"][1])

    def test_voltage_and_passage_in_both_languages(self):
        for lang, task, token in (
            ("ru", "У последовательно соединённых проводов разное удельное сопротивление. Как делится напряжение?", "R=ρL/S"),
            ("kk", "Тізбектей жалғанған өткізгіштердің меншікті кедергілері басқа. Кернеу қалай бөлінеді?", "R=ρL/S"),
            ("ru", "Вагон известной длины проходит мимо платформы. Определи время.", "длину объекта"),
            ("kk", "Ұзындығы белгілі пойыз көпірден өтіп барады. Өту уақыты қандай?", "нысанның ұзындығы"),
        ):
            ans = self.example("physics", task, lang)
            self.assertIn(token, " ".join(ans["hint_steps"]))

    def test_incircle_does_not_match_center_from_a_circle_equation(self):
        for lang, task in (
            ("ru", "Найди расстояние от центра вписанной окружности треугольника до прямой, содержащей сторону."),
            ("kk", "Үшбұрыштың іштей сызылған шеңберінің центрінен қабырға жатқан түзуге дейінгі қашықтық қандай?"),
        ):
            ans = self.example("math", task, lang, correct="2")
            self.assertIn("периметр", " ".join(ans["hint_steps"]))

    def test_rigid_beam_and_buoyancy(self):
        for lang, task, token in (
            ("kk", "Арқалықтың тіреулеріне түсетін күшті тап. Бір шетіне жүк ілінген.", "момент"),
            ("ru", "Найди реакции опор балки с грузом.", "момент"),
            ("kk", "Дене араласпайтын екі сұйыққа батырылған. Әр тығыздық белгілі, күштерді тап.", "тығыздығы"),
            ("ru", "Тело плавает на границе несмешивающихся жидкостей известной плотности.", "объём"),
        ):
            self.assertIn(token, " ".join(self.example("physics", task, lang)["hint_steps"]))

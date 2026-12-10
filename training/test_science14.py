import unittest

from app.leak import leaks_answer
from app.science14 import answer


class ScienceDiagnosisTests(unittest.TestCase):
    def check(self, subject, language, task, student, key):
        result = answer(dict(subject=subject, language=language, task=task, student_answer=student, correct_answer=key))
        self.assertIsNotNone(result)
        self.assertFalse(leaks_answer(str(result), key))
        self.assertTrue(result["check_question"].endswith("?"))
        self.assertTrue(2 <= len(result["hint_steps"]) <= 4)
        return result

    def test_induction_diagnosis_follows_numeric_ratio(self):
        text = "Катушка, 75 витков. Поток через один виток меняется. Найдите среднюю ЭДС."
        diagnosis = self.check("physics","ru",text,"0,08","6")["diagnosis"]
        self.assertIn("где в расчёте учтено число витков",diagnosis)
        self.assertNotIn("где в расчёте учтено число витков",self.check("physics","ru",text,"0,4","6")["diagnosis"])

    def test_evaporation_and_stage_consistency(self):
        text = "Массасы 200 г 12% қант ерітіндісіне 100 г 36% ерітінді қосты. 60 г су буланды. Соңғы үлесі қандай?"
        result = self.check("chemistry","kk",text,"20","25")
        self.assertIn("бөлімін қай кезеңде",result["diagnosis"])
        self.assertNotIn("бөлімін қай кезеңде",self.check("chemistry","kk",text,"16","25")["diagnosis"])

    def test_gas_work_by_gas_uses_difference_in_volume(self):
        text = "Газ при постоянном давлении сжали, а затем изохорно охладили. Найди работу газа."
        self.assertIn("Проверь знак",self.check("physics","ru",text,"720","−720")["diagnosis"])
        self.assertNotIn("Проверь знак",self.check("physics","ru",text,"540","−720")["diagnosis"])
        task = "Газ изобаралық процесте сығылды. Газдың жұмысын кДж-мен есепте."
        self.check("physics", "kk", task, "1.2", "−1.2")

    def test_gas_work_is_a_given_and_cycles_have_their_own_method(self):
        for task in ("При постоянном давлении газ совершил работу 40 Дж. Сколько молей газа в сосуде?",
                     "Газ изобарно расширился, затем вернулся по наклонной прямой. Найдите работу за цикл."):
            row = dict(subject="physics", language="ru", task=task, student_answer="7", correct_answer="4")
            self.assertIsNone(answer(row))

    def test_rotation_calls_for_two_signed_fluxes(self):
        task = "Катушка в 40 витков повернулась, её нормаль изменила направление. Найдите среднюю ЭДС."
        hint = self.check("physics", "ru", task, "12", "24")
        self.assertIn("нормали", hint["diagnosis"])

    def test_isotope_reports_fraction_substitution(self):
        text = "Элемент имеет два изотопа; средняя масса известна. Сколько процентов атомов относится к лёгкому?"
        result = self.check("chemistry","ru",text,"37,5","62,5")
        self.assertIn("подписаны ли изотопы", result["diagnosis"])
        self.assertNotIn("подписаны ли изотопы", self.check("chemistry","ru",text,"10","62,5")["diagnosis"])

    def test_molar_fraction_complement_distinct_from_mass_fraction(self):
        text = "Смесь содержит только два газа. Даны молярные массы и общая масса. Найдите мольную долю первого газа."
        self.assertIn("попало в числитель",self.check("chemistry","ru",text,"3/7","4/7")["diagnosis"])
        self.assertNotIn("попало в числитель", self.check("chemistry","ru",text,"0,6","4/7")["diagnosis"])

    def test_specific_physics_methods(self):
        for subject,lang,text,term in [
            ("physics","ru","Какова минимальная высота старта без трения для прохождения петли?", "реакции"),
            ("physics","kk","Кедергілер параллель және тізбектей қосылған. Шамның қуаты қандай?", "балама"),
            ("physics","ru","Пуля застряла в бруске. Какой путь брусок пройдёт по горизонтали до остановки под действием трения?", "импульс"),
            ("physics","ru","Постоянная масса идеального газа. Давление и температура изменились. Определите отношение объемов.","переверни"),
            ("chemistry","kk","Ca(OH)₂ ерітіндісіне артық CO₂ жіберілді. Тұнба массасын тап.","гидрокарбонатын")]:
            with self.subTest(text=text):
                result=self.check(subject,lang,text,"13","3.5")
                self.assertIn(term, str(result))

    def test_unrelated_or_ambiguous_questions_decline(self):
        for subject,text in [
            ("physics","Найдите амплитуду ЭДС самоиндукции катушки из 300 витков по изменению потока."),
            ("physics","Найди отношение давления газа в разных сосудах."),
            ("chemistry","Сравните массовую долю трёх изотопов со средней атомной массой."),
            ("chemistry","Соль частично кристаллизуется при испарении воды. Найдите долю соли."),
            ("informatics","Газ сжали при постоянном давлении. Найдите работу.")]:
            with self.subTest(text=text):
                self.assertIsNone(answer(dict(subject=subject,language="ru",task=text,student_answer="5",correct_answer="4")))

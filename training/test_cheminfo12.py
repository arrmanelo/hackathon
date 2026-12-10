import unittest

from app.cheminfo12 import CHEMISTRY, INFORMATICS, answer


def attempt(subject, task, correct="0,375", student="0,25", language="ru"):
    return answer(dict(subject=subject, task=task, correct_answer=correct,
                       student_answer=student, language=language))


class ChemistryInformaticsTransferTests(unittest.TestCase):
    def test_buffer_after_base(self):
        result = attempt("chemistry", "К ацетатному буферу добавили немного основания. Как теперь вычислить pH?")
        self.assertIn("сопряжённого", result["hint_steps"][0])
        self.assertIn("новые количества", result["hint_steps"][1])

    def test_alternate_hydrate(self):
        result = attempt("chemistry", "MgSO₄·7H₂O ерітіндісіндегі сусыз тұздың массалық үлесін есепте.",
                         language="kk")
        self.assertIn("кристалдық суы", result["check_question"])

    def test_ipv4_and_other_subject(self):
        task = "Найдите адрес сети и границы подсети 10.1.193.9/18."
        self.assertIn("старших битов", attempt("informatics", task)["hint_steps"][0])
        self.assertIsNone(attempt("math", task))

    def test_aggregation_before_distinct_not_covered(self):
        self.assertIsNone(attempt("informatics", "Как выполнить группировку с DISTINCT в SQL?"))

    def test_cache_hits_and_correct_diagnosis(self):
        result = attempt("informatics", "При вызове рекурсивной функции с кэшем учитываются базовые случаи. "
                         "Нужно ли считать вход, если значение уже вычисляли?", "да", "да")
        self.assertEqual("Ответ верный.", result["diagnosis"])
        self.assertIn("ветвление прекращается", result["hint_steps"][1])

    def test_card_shape(self):
        for cues, ru, kk in (*CHEMISTRY, *INFORMATICS):
            self.assertGreaterEqual(len(cues), 2)
            for wording in (ru, kk):
                self.assertEqual(len(wording), 4)
                self.assertTrue(wording[-1].endswith("?"))

    def test_limiting_concentration_and_mass_fraction(self):
        result = attempt("chemistry", "После полного осаждения сульфата бария найдите концентрацию оставшегося иона.")
        self.assertIn("конечный объём", result["hint_steps"][-1])
        result = attempt("chemistry", "Инертный песок смешан с карбонатом. После частичного разложения известна масса газа. Какова доля песка?")
        self.assertIn("проценты", result["hint_steps"][-1])

    def test_inverse_yield_and_limiting_mixture(self):
        result = attempt("chemistry", "Реакцияның әр сатысында шығым белгілі. Өнімді алу үшін бастапқы зат мөлшері қандай?", language="kk")
        self.assertIn("кері", result["hint_steps"][-1])
        result = attempt("chemistry", "У газовой смеси аргона и неона известна средняя молярная масса. Какова мольная доля аргона?", "0", "0")
        self.assertEqual("Ответ верный.", result["diagnosis"])
        self.assertIn("среднее совпало", result["hint_steps"][-1])

    def test_precedence_matching_and_network_are_different(self):
        result = attempt("informatics", "Сколько существует порядков задач, если завершение C требует завершения A?")
        self.assertIn("предшественники", result["hint_steps"][0])
        result = attempt("informatics", "Сколько совершенных паросочетаний содержит двудольный граф?")
        self.assertIn("свободные позиции", result["hint_steps"][0])
        result = attempt("informatics", "Какой максимальный поток допускает сеть с известными пропускными способностями?")
        self.assertIn("обратные рёбра", result["hint_steps"][0])

    def test_rounding_and_recurrence(self):
        result = attempt("informatics", "Файл разбит на кластеры, последний заполнен на четверть. Как вычислить размер файла?")
        self.assertIn("полезные байты", result["hint_steps"][-1])
        result = attempt("informatics", "Цикл три раза повторяет y=(y+7)%19. Чему равен итог?")
        self.assertIn("остаток", result["hint_steps"][-1])

    def test_neighboring_tasks_defer(self):
        for subject, task in (
            ("informatics", "Сколько рёбер содержит максимальное паросочетание двудольного графа?"),
            ("informatics", "У графа указаны длины рёбер. Каково число вершин?"),
            ("informatics", "Преобразовали формат файла, часть кластеров удалили. Сколько байтов стало?"),
            ("chemistry", "Ионный состав раствора дан. Найти концентрацию ионов."),
            ("chemistry", "Как давление изменяет скорость необратимой реакции газа?"),
        ):
            self.assertIsNone(attempt(subject, task), task)


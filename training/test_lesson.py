import unittest

from app.lesson import lesson


class LessonTests(unittest.TestCase):
    def exercise(self, subject, task, correct, student, language="ru"):
        return lesson(dict(subject=subject, language=language, task=task,
                           correct_answer=correct, student_answer=student))

    def test_combination_of_new_conditions(self):
        answer = self.exercise("math", "Известно, что хотя бы один из двух датчиков активен. Какова вероятность работы обоих?", "1/5", "1/4")
        self.assertIn("совместного", answer["hint_steps"][1])
        self.assertNotIn("1/5", str(answer))

    def test_new_hardware_setting(self):
        answer = self.exercise("informatics", "Семь дисков образуют RAID 5. Один диск отказал. Как организовано чтение?", "восстановление", "зеркало")
        # The leak filter can withhold a card when the requested target is itself a principle.
        if answer is not None:
            self.assertNotIn("восстановление", str(answer).lower())
        answer = self.exercise("informatics", "Семь дисков по три ТБ в RAID 5. Какова доступная ёмкость?", "18", "18")
        self.assertEqual(answer["diagnosis"], "Ответ верный.")
        self.assertIn("чётности", answer["hint_steps"][0])

    def test_collision_and_unknown_subject_abstain(self):
        text = "CPU уақытын және енгізу мен шығару уақытын өлшедік. LRU кэш беттерге қызмет етеді."
        self.assertIsNone(self.exercise("informatics", text, "18", "17", "kk"))
        self.assertIsNone(self.exercise("physics", "Семь дисков в RAID 5", "18", "21"))

    def test_new_solvent_mass(self):
        answer = self.exercise("chemistry", "Криоскопия: понижение температуры замерзания раствора и масса растворителя известны. Найдите моляльность.", "0,37", "3,7")
        self.assertIn("килограммах", answer["diagnosis"])

    def test_alternate_kazakh_body(self):
        answer = self.exercise("physics", "Жұқа диск биіктіктен сырғанамай домалап түсті. Энергиясы қалай бөлінеді?", "2:1", "1:1", "kk")
        self.assertIn("инерция моментін", answer["hint_steps"][0])

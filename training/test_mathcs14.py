import unittest

from app.mathcs14 import answer
from app.leak import leaks_answer


def ask(task, correct, student, subject="math", language="ru"):
    row = dict(task=task, correct_answer=str(correct), student_answer=str(student),
               subject=subject, language=language)
    result=answer(row)
    if result:
        text=' '.join([result['diagnosis'],*result['hint_steps'],result['check_question']])
        assert not leaks_answer(text,row['correct_answer'])
        assert 2<=len(result['hint_steps'])<=4
    return result


class MethodTransferTests(unittest.TestCase):
    def test_modulus_misconception_and_different_input(self):
        text="Каков модуль комплексного числа (3 − 4i)^3?"
        self.assertIn("суммой модулей",ask(text,125,343)["diagnosis"])
        self.assertNotIn("совпадает",ask(text,125,17)["diagnosis"])
        self.assertIsNone(ask(text.replace("^3","^3 + i"),124,17))
        self.assertIsNone(ask("Найдите аргумент комплексного числа (3−4i)^3",125,17))

    def test_leading_zero_and_permutation(self):
        text=("Сколько трёхсимвольных кодов без повторений из цифр 0, 2, 4, "
              "если сумма цифр делится на три? Ноль в начале разрешён.")
        self.assertIn("начальным нулём",ask(text,6,4)["diagnosis"])
        self.assertIn("исключи порядки",ask(text.replace("разрешён","запрещён"),4,6)["hint_steps"][-1])
        self.assertIsNone(ask(text.replace("на три","на пять"),6,4))

    def test_relative_choices_and_condition(self):
        text="Трое независимо и равновероятно выбирают стол. Известно, что первые два выбрали разные. Какова вероятность, что третий выберет отличный от обоих?"
        self.assertIn("знаменателе",ask(text,"1/3","1/9")["hint_steps"][-1])
        self.assertIsNone(ask(text.replace("равновероятно","неравновероятно"),"1/3","1/9"))
        pencils="Жеті қызыл және алты көк шардан қайтарусыз алады. Алғашқы екеуінің түстері әртүрлі. Үшінші шардың қызыл болу ықтималдығы қандай?"
        self.assertIn("қалған",ask(pencils,"6/11","7/13",language="kk")["hint_steps"][-1])
        self.assertIsNone(ask(pencils.replace("көк","ақ және көк"),"6/11","7/13",language="kk"))

    def test_geometry_and_number_line(self):
        task="Прямоугольник вписан в окружность диаметра 17. Его сторона равна 8. Чему равен периметр?"
        self.assertIn("a²+b²=d²", " ".join(ask(task,46,34)["hint_steps"]))
        self.assertIsNone(ask(task.replace("вписан в окружность","описан вокруг окружности"),46,34))
        task="На числовой прямой сумма расстояний от x до точек −3 и 2 равна 7. Найди расстояние между двумя возможными положениями x."
        self.assertIn("длиной отрезка",ask(task,7,5)["diagnosis"])
        self.assertIsNone(ask(task.replace("сумма","разность"),7,5))

    def test_shortest_path_checks_costs(self):
        task="Неориентированный граф имеет рёбра A–B: 1, B–C: 8, A–D: 2, D–C: 3. Найди длину кратчайшего пути из A в C."
        self.assertIn("совпадает с длиной",ask(task,5,9,"informatics")["diagnosis"])
        self.assertIsNone(ask(task,6,9,"informatics"))
        self.assertIsNone(ask(task.replace("B–C: 8","B–C: -8"),5,9,"informatics"))

    def test_binary_search_traces_student_result(self):
        task="a=[1,5,8,12,14,20,21], x=12, l=0, r=7. Пока l<r, m=(l+r)//2; если a[m]<x, то l=m+1, иначе r=m. Сколько раз выполнено сравнение a[m]<x?"
        diagnosis=ask(task,3,4,"informatics")["diagnosis"]
        self.assertIn("условия цикла",diagnosis)
        self.assertNotIn("одна лишняя",diagnosis)
        kk=ask(task,3,4,"informatics","kk")["diagnosis"]
        self.assertNotIn("бір тексеру артық",kk)
        self.assertIsNone(ask(task.replace("r=7","r=9"),3,4,"informatics"))
        self.assertIsNone(ask(task.replace("l=m+1","l=m"),3,4,"informatics"))

    def test_stream_and_cache(self):
        task="Каждое число образует пары с ранее встреченными равными числами. Поток: 6, 2, 6, 6, 2. Сколько пар создано?"
        self.assertIn("повторных",ask(task,4,3,"informatics")["diagnosis"])
        self.assertIsNone(ask(task.replace("равными","большими"),4,3,"informatics"))
        task="Кэш объединяет запросы одного блока, пока идёт чтение. Сколько чтений с диска будет?"
        self.assertIn("два множества",ask(task,5,6,"informatics")["hint_steps"][0])
        self.assertIsNone(ask(task.replace("объединяет","пропускает"),5,6,"informatics"))

    def test_circular_queue_and_tombstones(self):
        task="Кольцевая очередь ёмкости 9 использует индексы с нуля. В какой индекс добавляется следующий элемент?"
        self.assertIn("остаток",ask(task,5,4,"informatics")["hint_steps"][1])
        self.assertIsNone(ask(task.replace("с нуля","с единицы"),5,4,"informatics"))
        task="При поиске в хеш-таблице с линейным пробированием после удаления остаётся метка. Сколько ячеек проверит поиск?"
        self.assertIn("действительно пустом",ask(task,4,3,"informatics")["hint_steps"][1])
        self.assertIsNone(ask(task.replace("линейным пробированием","цепочками"),4,3,"informatics"))

import unittest

from app.retrieval import lookup


class RetrievalTests(unittest.TestCase):
    def test_unrelated_problems_abstain(self):
        examples = [
            ("physics", "ru", "Две когерентные волны приходят в точку с разностью хода. Найди условие гашения."),
            ("math", "kk", "Үшбұрыштың үш қабырғасы белгілі. Оның іштей сызылған шеңберінің радиусын қалай табуға болады?"),
            ("informatics", "ru", "Объясни, как разрешаются коллизии в хеш-таблице с цепочками."),
        ]
        for subject, language, task in examples:
            with self.subTest(task=task):
                self.assertIsNone(lookup(dict(subject=subject, language=language, task=task)))

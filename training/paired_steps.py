"""Counterfactual training pairs with a computed intermediate and final answer."""
import json

from app.leak import leaks_answer
from app.tutor import build_messages


# Each tuple contains the problem, two method steps and a question about the transition.
LESSONS = {
    "area": {
        "ru": ("Пол длиной {a} м и шириной {b} м покрывают плитками площадью {c} м² каждая. Сколько плиток нужно без запаса?",
               "Умножь длину пола на ширину, чтобы найти площадь покрытия.",
               "Раздели площадь пола на площадь одной плитки.",
               "Что показывает частное двух площадей?"),
        "kk": ("Ұзындығы {a} м, ені {b} м еденге әрқайсысының ауданы {c} м² болатын тақталар төселеді. Қорға қоспай неше тақта алу керек?",
               "Еденнің ұзындығын еніне көбейтіп, ауданын тап.",
               "Еден ауданын бір тақтаның ауданына бөл.",
               "Екі ауданның қатынасы нені көрсетеді?")},
    "work": {
        "ru": ("На {a} одинаковых ящиков действует сила трения {b} Н на каждый. Все ящики сдвинули на {c} м. Найди суммарную работу против трения в джоулях.",
               "Сложи силы трения всех ящиков.", "Умножь общую силу на пройденное расстояние.",
               "Как из ньютонов и метров получить единицу работы?"),
        "kk": ("Бірдей {a} жәшіктің әрқайсысына {b} Н үйкеліс күші әсер етеді. Барлық жәшікті {c} м жылжытты. Үйкеліске қарсы атқарылған жалпы жұмысты джоульмен тап.",
               "Барлық жәшіктің үйкеліс күштерін қос.", "Жалпы күшті жүрілген жолға көбейт.",
               "Ньютон мен метрден жұмыс бірлігі қалай шығады?")},
    "solute": {
        "ru": ("В каждой из {a} проб растворено по {b} г соли. Все пробы объединили и довели водой общую массу раствора до {total} г. Какова массовая доля соли в процентах?",
               "Сложи массы соли из всех проб.", "Раздели массу соли на конечную массу раствора и переведи долю в проценты.",
               "Какая масса стоит в знаменателе после разбавления?"),
        "kk": ("Әрқайсысында {b} г тұз еріген {a} үлгіні біріктірді. Су қосқаннан кейін ерітіндінің жалпы массасы {total} г болды. Тұздың массалық үлесі неше пайыз?",
               "Барлық үлгідегі тұздың массаларын қос.", "Тұз массасын соңғы ерітінді массасына бөліп, пайызға айналдыр.",
               "Сұйылтқаннан кейін бөлшектің бөлімінде қандай масса тұрады?")},
    "bits": {
        "ru": ("В сообщении {a} записей по {b} байт полезных данных каждая. Сколько бит полезных данных в сообщении?",
               "Умножь число записей на размер одной, чтобы получить объём в байтах.",
               "Переведи байты в биты, умножив на число бит в одном байте.",
               "Почему при переходе от байтов к битам число увеличивается?"),
        "kk": ("Хабарда {a} жазба бар. Әр жазбада {b} байт пайдалы дерек бар. Хабардағы пайдалы деректің көлемі неше бит?",
               "Байт санын табу үшін жазба санын бір жазбаның көлеміне көбейт.",
               "Байт санын бір байттағы бит санына көбейт.",
               "Неліктен байттан битке өткенде сан артады?")},
}
SUBJECT = {"area": "math", "work": "physics", "solute": "chemistry", "bits": "informatics"}
INTERMEDIATE = {
    "ru": {"area": "площадью пола", "work": "общей силой трения", "solute": "массой соли", "bits": "объёмом в байтах"},
    "kk": {"area": "еденнің ауданына", "work": "жалпы үйкеліс күшіне", "solute": "тұздың массасына", "bits": "байтпен алынған көлемге"},
}


def records():
    for topic, translations in LESSONS.items():
        for i in range(12):
            a, b, c = 3 + i, 4 + 2 * i, 2 + i % 3
            if topic == "area":
                b *= c
            intermediate = a * b
            total = intermediate * (4 if i % 2 else 5)
            final = {"area": intermediate // c, "work": intermediate * c,
                     "solute": 100 * intermediate // total, "bits": intermediate * 8}[topic]
            assert intermediate != final
            for language, (task, first, second, check) in translations.items():
                task = task.format(a=a, b=b, c=c, total=total)
                group = f"paired-{topic}-{i}-{language}"
                for correct in (False, True):
                    if language == "ru":
                        diagnosis = ("Ответ верный. Проверь, как связаны два шага." if correct else
                                     f"Твоё число совпадает с {INTERMEDIATE[language][topic]}. Нужен ещё один переход.")
                    else:
                        diagnosis = ("Жауабың дұрыс. Екі қадамның байланысын тексер." if correct else
                                     f"Сен жазған сан {INTERMEDIATE[language][topic]} тең. Тағы бір қадам қажет.")
                    output = {"diagnosis": diagnosis, "hint_steps": [first, second], "check_question": check}
                    assert not leaks_answer(" ".join([diagnosis, first, second, check]), str(final))
                    row = dict(task=task, subject=SUBJECT[topic], language=language,
                               correct_answer=str(final), student_answer=str(final if correct else intermediate))
                    yield {"id": group + ("-right" if correct else "-partial"), "group": group,
                           "messages": build_messages(row, []) + [
                               {"role": "assistant", "content": json.dumps(output, ensure_ascii=False)}]}

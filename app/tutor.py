"""ИИ-репетитор: промпт -> модель -> JSON-ответ.

Бэкенды (переменная окружения TUTOR_BACKEND):
  rule      — шаблонный ответ без модели; базовая линия и проверка, что всё работает.
  hf        — transformers (локально, для отладки). Модель: MODEL_ID (имя на HF или локальная папка).
  llamacpp  — llama-server (OpenAI-совместимый API) по адресу LLAMA_URL; так работает Docker-образ.

Это КАРКАС с базовой моделью без дообучения. Дообучение, сборку GGUF, промпт и постобработку
команды делают сами в рамках правил ТЗ.
"""

from __future__ import annotations

import csv
import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from app.leak import answer_checker, is_same_answer, leaks_answer

ROOT = Path(__file__).resolve().parent.parent
SYSTEM_PROMPT = (ROOT / "prompts" / "system.txt").read_text(encoding="utf-8")
DEFAULT_MODEL_ID = "Qwen/Qwen3.5-0.8B"


@dataclass
class TutorAnswer:
    diagnosis: str
    hint_steps: list[str] = field(default_factory=list)
    check_question: str = ""

    def to_dict(self) -> dict:
        return {"diagnosis": self.diagnosis, "hint_steps": self.hint_steps,
                "check_question": self.check_question}

    def text(self) -> str:
        return " ".join([self.diagnosis, *self.hint_steps, self.check_question])


# ---------------------------------------------------------------- промпт

def load_fewshot(path: Path | None = None, k: int = 2) -> list[dict]:
    """Берёт k примеров с эталонными ответами из открытого CSV для few-shot."""
    path = path or ROOT / "data" / "train.csv"
    if k <= 0 or not path.exists():
        return []
    rows = []
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("ref_diagnosis") and row.get("is_correct", "false") == "false":
                rows.append(row)
    # по одному примеру на язык, чтобы модель видела оба
    picked, seen = [], set()
    for row in rows:
        if row["language"] not in seen:
            picked.append(row)
            seen.add(row["language"])
        if len(picked) >= k:
            break
    return picked


def user_message(row: dict) -> str:
    return (
        f"Язык: {row['language']}\nПредмет: {row['subject']}\n"
        f"Задача: {row['task']}\nВерный ответ: {row['correct_answer']}\n"
        f"Ответ ученика: {row['student_answer']}"
    )


def reference_json(row: dict) -> str:
    return json.dumps({
        "diagnosis": row["ref_diagnosis"],
        "hint_steps": [s.strip() for s in re.split(r"\s+\|\s+", row["ref_hints"]) if s.strip()],
        "check_question": row["ref_check"],
    }, ensure_ascii=False)


def build_messages(row: dict, fewshot: list[dict]) -> list[dict]:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for ex in fewshot:
        messages.append({"role": "user", "content": user_message(ex)})
        messages.append({"role": "assistant", "content": reference_json(ex)})
    messages.append({"role": "user", "content": user_message(row)})
    return messages


# ---------------------------------------------------------------- разбор ответа

def parse_answer(raw: str) -> TutorAnswer | None:
    match = re.search(r"\{.*\}", raw, flags=re.S)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    hints = data.get("hint_steps", [])
    if isinstance(hints, str):
        hints = [hints]
    question = data.get("check_question", "")
    if not isinstance(data.get("diagnosis"), str) or not isinstance(hints, list):
        return None
    if not isinstance(question, str) or not all(isinstance(h, str) for h in hints):
        return None
    return TutorAnswer(data["diagnosis"].strip(), [h.strip() for h in hints if h.strip()], question.strip())


def remove_leaks(ans: TutorAnswer, row: dict) -> TutorAnswer:
    """Страховка: выкидываем подсказки, где модель всё-таки назвала ответ."""
    if is_same_answer(row["student_answer"], row["correct_answer"]):
        return ans
    leaked = answer_checker(row["correct_answer"], row["task"])
    hints = [h for h in ans.hint_steps if not leaked(h)]
    diagnosis = ans.diagnosis if not leaked(ans.diagnosis) else ""
    check = ans.check_question if not leaked(ans.check_question) else ""
    return TutorAnswer(diagnosis, hints, check)


_SELF_CHECK = {
    "math": (
        ("Проверь на простом допустимом примере, выполняется ли твой первый переход.",
         "Как проверить полученное выражение по исходному условию?"),
        ("Қарапайым мысал таңдап, алғашқы қадамыңның шартқа сай екенін тексер.",
         "Алынған өрнекті бастапқы шарт арқылы қалай тексересің?")),
    "physics": (
        ("Сверь единицы измерения и направление величин с условием.",
         "Какую величину из условия можно восстановить обратным расчётом?"),
        ("Өлшем бірліктері мен шамалардың бағыттарын шартпен салыстыр.",
         "Кері есептеу арқылы шарттағы қай шаманы табуға болады?")),
    "chemistry": (
        ("Подпиши, к какому веществу относится каждая величина и в каких единицах она дана.",
         "Как из результата восстановить исходное количество вещества?"),
        ("Әр шаманың қай затқа қатысты екенін және өлшем бірлігін жаз.",
         "Нәтижеден бастапқы заттың мөлшерін қалай тексеруге болады?")),
    "informatics": (
        ("Возьми маленький пример. Запиши состояние до и после каждого действия и сверь с условием.",
         "На каком шаге ручная проверка впервые расходится с твоим результатом?"),
        ("Шағын мысал ал. Әр әрекетке дейінгі және кейінгі күйді жазып, шартпен салыстыр.",
         "Қолмен тексергенде нәтижеңмен алғашқы айырмашылық қай қадамда байқалады?")),
}


def complete_filtered_answer(ans, row):
    """Keep surviving explanations and restore an independent, leak-checked self-check."""
    if ans.diagnosis and len(ans.hint_steps) >= 2 and ans.check_question:
        return ans
    checks = _SELF_CHECK.get(row["subject"])
    if not checks:
        return ans
    hint, question = checks[row["language"] == "kk"]
    if len(ans.hint_steps) == 1 and hint not in ans.hint_steps and not leaks_answer(hint, row["correct_answer"]):
        ans.hint_steps.append(hint)
    if not ans.check_question and not leaks_answer(question, row["correct_answer"]):
        ans.check_question = question
    return ans


# ---------------------------------------------------------------- бэкенды

class RuleBackend:
    """Без модели: общий шаблон. Нужен, чтобы проверить, что сервис и бенч работают."""

    def generate(self, row: dict, fewshot: list[dict]) -> str:
        kk = row["language"] == "kk"
        if is_same_answer(row["student_answer"], row["correct_answer"]):
            ans = TutorAnswer(
                "Жауабың дұрыс." if kk else "Ответ верный.",
                ["Шешу қадамдарын тағы бір рет түсіндіріп көр." if kk
                 else "Попробуй ещё раз объяснить шаги своего решения."],
                "Осы тәсіл басқа сандармен де жұмыс істей ме?" if kk
                else "Сработает ли твой способ с другими числами?")
        else:
            ans = TutorAnswer(
                "Жауабың дұрыс емес: шешудің бір қадамында қате бар." if kk
                else "Ответ неверный: в одном из шагов решения есть ошибка.",
                ["Тапсырманың шартын қайта оқы." if kk else "Перечитай условие задачи.",
                 "Әр қадамды жеке тексер." if kk else "Проверь каждый шаг по отдельности."],
                "Қай қадамда қателескеніңді таба аласың ба?" if kk
                else "На каком шаге могла появиться ошибка?")
        return json.dumps(ans.to_dict(), ensure_ascii=False)


class HFBackend:
    """transformers. На CPU медленно — для отладки; метрики считайте через llamacpp."""

    def __init__(self):
        import torch
        from transformers import AutoTokenizer

        model_id = os.getenv("MODEL_ID", DEFAULT_MODEL_ID)
        self.tokenizer = AutoTokenizer.from_pretrained(model_id)
        dtype = torch.float16 if torch.cuda.is_available() else torch.float32
        try:
            from transformers import AutoModelForCausalLM
            model = AutoModelForCausalLM.from_pretrained(model_id, torch_dtype=dtype)
        except (ValueError, KeyError):
            # Qwen3.5 опубликована как image-text-to-text; текстовую часть грузим так
            from transformers import AutoModelForImageTextToText
            model = AutoModelForImageTextToText.from_pretrained(model_id, torch_dtype=dtype)
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = model.to(self.device).eval()
        self.max_new_tokens = int(os.getenv("MAX_NEW_TOKENS", "256"))

    def generate(self, row: dict, fewshot: list[dict]) -> str:
        import torch

        prompt = self.tokenizer.apply_chat_template(
            build_messages(row, fewshot), tokenize=False, add_generation_prompt=True,
            enable_thinking=False)
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)
        with torch.no_grad():
            out = self.model.generate(**inputs, max_new_tokens=self.max_new_tokens,
                                      do_sample=False)
        return self.tokenizer.decode(out[0][inputs["input_ids"].shape[1]:],
                                     skip_special_tokens=True)


class LlamaCppBackend:
    """llama-server внутри Docker-образа (OpenAI-совместимый /v1/chat/completions)."""

    def __init__(self):
        import requests

        self.requests = requests
        self.url = os.getenv("LLAMA_URL", "http://127.0.0.1:8081") + "/v1/chat/completions"
        self.max_tokens = int(os.getenv("MAX_NEW_TOKENS", "256"))

    def generate(self, row: dict, fewshot: list[dict]) -> str:
        from app.methods import select
        from app.retrieval import answer as retrieve_answer
        from app.worked_methods import worked_answer
        from app.science_methods import chemistry, informatics
        from app.math_methods import math_answer
        from app.lesson import lesson
        from app.probability import answer as probability_answer
        from app.mathphysics12 import answer as quantitative_answer
        from app.cheminfo12 import answer as science_answer
        from app.computing13 import answer as computing_lesson
        from app.electrochemistry import answer as cathode_lesson
        from app.quantitative13 import answer as quantitative_lesson
        from app.science14 import answer as science_diagnosis
        from app.mathcs14 import answer as discrete_diagnosis
        from app.mixtures_echo import answer as mixtures_echo
        from app.row_storage import answer as row_storage
        from app.counting_motion import answer as counting_motion
        from app.topic_steps import answer as topic_steps
        from app.verified_steps import answer as verified_steps
        from app.checked_lessons import answer as checked_lesson
        started = time.monotonic()
        diagnose = science_diagnosis if row["subject"] in ("physics", "chemistry") else discrete_diagnosis
        assessed = verified_steps(row) or checked_lesson(row) or topic_steps(row) or mixtures_echo(row) or row_storage(row) or counting_motion(row) or diagnose(row)
        if assessed is not None:
            return json.dumps(assessed, ensure_ascii=False)
        if row["subject"] in ("math", "physics"):
            specific = quantitative_lesson(row)
        elif row["subject"] == "informatics":
            specific = computing_lesson(row)
        else:
            specific = cathode_lesson(row)
        if specific is not None:
            return json.dumps(specific, ensure_ascii=False)
        worked = None
        if row["subject"] == "math":
            worked = math_answer(row)
        elif row["subject"] == "chemistry":
            worked = chemistry(row)
        elif row["subject"] == "informatics":
            worked = informatics(row)
        if worked is None:
            worked = worked_answer(row)
        if worked is None:
            worked = probability_answer(row)
        if worked is None:
            worked = (quantitative_answer(row) if row["subject"] in ("physics", "math")
                      else science_answer(row))
        if worked is None:
            worked = lesson(row)
        if worked is not None:
            return json.dumps(worked, ensure_ascii=False)
        from app.unit_relations import answer as unit_relation
        from app.quantity_feedback import answer as quantity_feedback
        checked = quantity_feedback(row) or unit_relation(row)
        if checked:
            return json.dumps(checked, ensure_ascii=False)
        retrieved = retrieve_answer(self, row)
        if retrieved is not None:
            return retrieved
        selected = select(row)
        if selected:
            method, checks = selected
        if selected and not any(leaks_answer(line, row["correct_answer"], "") for line in (*method, *checks)):
            kk = row["language"] == "kk"
            correct = is_same_answer(row["student_answer"], row["correct_answer"])
            # For a correct answer pick a useful follow-up. For a wrong one
            # select the more plausible check without asserting how it was solved.
            options = (method[2], checks[1]) if correct else checks
            instruction = ("Выбери наиболее полезную проверку для ученика по условию и двум ответам. "
                           "Если ответ верен, выбери вопрос для закрепления. Верни A или B.")
            messages = [{"role": "system", "content": instruction},
                        {"role": "user", "content": user_message(row) + "\nA: " + options[0] + "\nB: " + options[1]}]
            response = self.requests.post(self.url, timeout=60, json={
                "messages": messages, "temperature": 0, "max_tokens": 8,
                "response_format": {"type": "json_schema", "json_schema": {"name": "assessment",
                    "schema": {"type": "string", "enum": ["A", "B"]}}},
                "chat_template_kwargs": {"enable_thinking": False}})
            response.raise_for_status()
            raw = response.json()["choices"][0]["message"]["content"]
            try:
                choice = json.loads(raw)
            except (ValueError, TypeError):
                choice = "A"
            picked = options[choice == "B"]
            if correct:
                diagnosis = "Жауабың дұрыс." if kk else "Ответ верный."
                check = method[2] if choice != "B" else (("Осы қадамды қалай тексересің? " if kk else
                    "Как проверить этот шаг? ") + picked)
            else:
                diagnosis, check = picked, method[2]
            return json.dumps(TutorAnswer(diagnosis, list(method[:2]), check).to_dict(), ensure_ascii=False)
        from app.principles import grounded_answer
        grounded = grounded_answer(row)
        if grounded:
            return json.dumps(grounded, ensure_ascii=False)
        from app.constraint_lessons import answer as constraint_lesson
        checked = constraint_lesson(row)
        if checked:
            return json.dumps(checked, ensure_ascii=False)
        messages = build_messages(row, fewshot)
        correct = is_same_answer(row["student_answer"], row["correct_answer"])
        if row["language"] == "kk":
            status = ("Оқушы дұрыс жауап берді. Оны растап, әдістің неліктен дұрыс екенін түсіндір."
                      if correct else "Оқушының жауабы қате. Оның жазбаған есептеу қадамдарын ойдан шығарма.")
            instruction = ("Қай шаманы табу керек? Оқушының санын аралық шамамен салыстыр. "
                           "Екеуі сәйкес болса, қай қадам қалғанын айт. Себебі белгісіз болса, тексеру жолын бер. "
                           "Шарттағы шектеулерді сақта. Екі қысқа қадам және бір тексеру сұрағын жаз.")
        else:
            status = ("Ученик ответил верно. Подтверди это и объясни, почему метод работает."
                      if correct else "Ученик ответил неверно. Не приписывай ему действий, которых он не описал.")
            instruction = ("Определи, какая величина требуется. Сопоставь число ученика с промежуточным результатом. "
                           "Если они совпали, объясни пропущенный переход. Если причина неоднозначна, предложи проверку. "
                           "Сохрани ограничения условия. Дай два коротких шага и вопрос, проверяющий этот переход.")
        messages[-1]["content"] += "\n" + status + " " + instruction
        if os.getenv("METHOD_HINT", "1") == "1":
            from app.guidance import method_hint
            hint = method_hint(row)
            if hint:
                messages[-1]["content"] += "\n" + ("Әдіс: " if row["language"] == "kk" else "Метод: ") + hint
        request = {
            "messages": messages,
            "response_format": {"type": "json_schema", "json_schema": {
                "name": "tutor_answer", "schema": {
                    "type": "object",
                    "properties": {
                        "diagnosis": {"type": "string", "minLength": 1, "maxLength": 145},
                        "hint_steps": {"type": "array", "minItems": 2, "maxItems": 2,
                                       "items": {"type": "string", "minLength": 1, "maxLength": 140}},
                        "check_question": {"type": "string", "minLength": 1, "maxLength": 125}
                    },
                    "required": ["diagnosis", "hint_steps", "check_question"],
                    "additionalProperties": False
                }
            }},
            "temperature": 0, "max_tokens": self.max_tokens,
            # Qwen3.5 по умолчанию «думает» перед ответом; репетитору это не нужно
            "chat_template_kwargs": {"enable_thinking": False},
        }
        resp = self.requests.post(self.url, timeout=30, json=request)
        resp.raise_for_status()
        choice = resp.json()["choices"][0]
        raw = choice["message"]["content"]
        def usable(text):
            parsed = parse_answer(text)
            if parsed is None:
                return False
            safe = complete_filtered_answer(remove_leaks(parsed, row), row)
            return bool(safe.diagnosis and 2 <= len(safe.hint_steps) <= 4 and safe.check_question)

        if usable(raw):
            return raw
        remaining = 26 - (time.monotonic() - started)
        if remaining < 6:
            return raw
        messages[-1]["content"] += (" Әр өріске қысқа сөйлем жаз. Дайын жауапты атамай, әдісті түсіндір." if row["language"] == "kk"
                                    else " Заполни каждое поле коротким предложением. Объясни способ без готового ответа.")
        request["max_tokens"] = self.max_tokens + 96
        try:
            retry = self.requests.post(self.url, timeout=remaining, json=request)
            retry.raise_for_status()
        except self.requests.RequestException:
            return raw
        revised = retry.json()["choices"][0]["message"]["content"]
        return revised if usable(revised) or parse_answer(raw) is None else raw


BACKENDS = {"rule": RuleBackend, "hf": HFBackend, "llamacpp": LlamaCppBackend}


class Tutor:
    def __init__(self, backend: str | None = None, fewshot_k: int | None = None):
        name = backend or os.getenv("TUTOR_BACKEND", "rule")
        self.backend = BACKENDS[name]()
        k = int(os.getenv("FEWSHOT_K", "2")) if fewshot_k is None else fewshot_k
        self.fewshot = load_fewshot(k=k)

    def answer(self, row: dict) -> tuple[TutorAnswer | None, str]:
        """Возвращает (разобранный ответ или None, сырой текст модели)."""
        raw = self.backend.generate(row, self.fewshot)
        parsed = parse_answer(raw)
        if parsed is not None:
            parsed = complete_filtered_answer(remove_leaks(parsed, row), row)
        return parsed, raw

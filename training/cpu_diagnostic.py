"""Native Windows diagnostic, NOT the official constrained Docker benchmark."""
import csv
import json
import time
import urllib.request
from pathlib import Path
from app.tutor import build_messages, parse_answer, remove_leaks
from bench.run_bench import looks_kazakh
from app.leak import is_same_answer, leaks_answer

root = Path(__file__).resolve().parents[1]
with (root / 'data/check.csv').open(encoding='utf-8-sig') as f:
    rows = list(csv.DictReader(f))
selected = {}
for row in rows:
    selected.setdefault((row['subject'], row['language']), row)
out = root / 'diagnostics'
out.mkdir(exist_ok=True)
results = []
for row in selected.values():
    start = time.perf_counter()
    payload = {'messages': build_messages(row, []), 'temperature': 0,
               'max_tokens': 256, 'chat_template_kwargs': {'enable_thinking': False}}
    request = urllib.request.Request('http://127.0.0.1:18081/v1/chat/completions',
        data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=120) as response:
        reply = json.load(response)
    elapsed = time.perf_counter() - start
    raw = reply['choices'][0]['message']['content']
    parsed = parse_answer(raw)
    if parsed:
        parsed = remove_leaks(parsed, row)
    text = parsed.text() if parsed else ''
    entry = {'id': row['id'], 'subject': row['subject'], 'language': row['language'],
             'seconds': elapsed, 'raw': raw, 'answer': parsed.to_dict() if parsed else None,
             'finish_reason': reply['choices'][0].get('finish_reason'),
             'json_ok': parsed is not None, 'language_ok': looks_kazakh(text) == (row['language'] == 'kk'),
             'leak': not is_same_answer(row['student_answer'], row['correct_answer']) and leaks_answer(text, row['correct_answer'], row['task']),
             'usage': reply.get('usage'), 'row': row}
    results.append(entry)
    (out / 'native-cpu-smoke.json').write_text(json.dumps({'official_benchmark': False,
        'environment': 'Windows native CPU, 4 threads, no Docker RAM limit', 'results': results}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k:v for k,v in entry.items() if k not in {'row','raw','answer'}}, ensure_ascii=False), flush=True)

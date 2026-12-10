"""Paired native CPU experiment. Use one held-out training task per subject/language."""
import csv
import json
from pathlib import Path
import statistics
import subprocess
import time
import urllib.request
import sys
import argparse
from app.guidance import method_hint
from app.tutor import build_messages, parse_answer, remove_leaks

p = argparse.ArgumentParser()
p.add_argument("server", type=Path)
p.add_argument("q8", type=Path)
p.add_argument("q6", type=Path)
a = p.parse_args()
root = Path(__file__).resolve().parents[1]
ids = {json.loads(line)["id"] for line in (root/"training/prepared/validation.jsonl").read_text(encoding="utf8").splitlines()}
with (root/"data/train.csv").open(encoding="utf-8-sig") as f:
    sample = {}
    for row in csv.DictReader(f):
        if row["id"] in ids:
            sample.setdefault((row["subject"],row["language"]),row)
out = root/"diagnostics"
out.mkdir(exist_ok=True)
for version,model,with_hint in [('q8',a.q8,False),('q6',a.q6,False),('q6-method',a.q6,True)]:
    log=(out/(version+'.log')).open('w',encoding='utf8')
    proc=subprocess.Popen([str(a.server),'-m',str(model),'-t','4','-c','4096','-ngl','0','--host','127.0.0.1','--port','18473'],stdout=log,stderr=log)
    try:
        for _ in range(120):
            if proc.poll() is not None:
                raise RuntimeError('Server exited; see '+log.name)
            try:
                with urllib.request.urlopen('http://127.0.0.1:18473/health',timeout=1): break
            except OSError: time.sleep(0.5)
        records=[]
        for row in sample.values():
            messages=build_messages(row,[])
            hint=method_hint(row) if with_hint else ''
            if hint: messages[-1]['content']+='\n'+('Әдіс: ' if row['language']=='kk' else 'Метод: ')+hint
            start=time.monotonic()
            req=urllib.request.Request('http://127.0.0.1:18473/v1/chat/completions',data=json.dumps(dict(messages=messages,temperature=0,max_tokens=256,chat_template_kwargs=dict(enable_thinking=False))).encode(),headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(req,timeout=120) as res: reply=json.load(res)
            elapsed=time.monotonic()-start
            raw=reply['choices'][0]['message']['content']
            parsed=parse_answer(raw)
            ans=remove_leaks(parsed,row) if parsed else None
            records.append(dict(id=row['id'],task=row['task'],student=row['student_answer'],correct=row['correct_answer'],reference=row['ref_diagnosis'],answer=ans.to_dict() if ans else None,hint=hint,seconds=elapsed,timings=reply.get('timings'),usage=reply['usage']))
        (out/(version+'.json')).write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
        print(version, len(records), 'mean seconds',statistics.mean(r['seconds'] for r in records),flush=True)
    finally:
        proc.terminate()
        proc.wait(timeout=20)
        log.close()

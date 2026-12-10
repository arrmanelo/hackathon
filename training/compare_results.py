"""Summarize one Docker v2 run against the two measured v1 runs."""
import json
import argparse
import statistics
from pathlib import Path

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def main():
    p = argparse.ArgumentParser()
    p.add_argument('v1_comparison', type=Path)
    args = p.parse_args()
    root = Path(__file__).resolve().parents[1]
    previous = read(args.v1_comparison)
    previous = [r for r in previous['runs'] if r['variant']=='solution']
    current = root/'diagnostics/docker-v2'
    result = read(current/'bench_results.json')
    metrics = result['metrics']
    assert len(result['answers']) == metrics['records'] == 100
    baseline = statistics.mean(r['latency_avg_s'] for r in previous)
    strict = []
    for row in result['answers']:
        answer = row['answer'] or {}
        hints = answer.get('hint_steps') or []
        if not (answer.get('diagnosis') and answer.get('check_question') and 2<=len(hints)<=4 and all(hints)):
            strict.append(row['id'])
    summary = {
        'v1_runs_seconds': [r['latency_avg_s'] for r in previous],
        'v2_metrics': metrics,
        'v2_mean_speedup_over_v1_mean': baseline / metrics['latency_avg_s'],
        'v2_max_seconds': max(r['latency'] for r in result['answers']),
        'v2_peak_mib': int((current/'memory-peak-bytes.txt').read_text(encoding='utf-8-sig'))/2**20,
        'v2_strict_structure_failures': strict,
        'v2_model_mib': (root/'models/model.gguf').stat().st_size/2**20,
        'official_judge_run':False,
    }
    print(json.dumps(summary,indent=2))
    (root/'diagnostics/comparison.json').write_text(json.dumps(summary,indent=2),encoding='utf8')

if __name__=='__main__':
    main()

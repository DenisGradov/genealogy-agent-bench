"""Score every result under results/ and write LEADERBOARD.md.

Usage: python tools/leaderboard.py [--results DIR] [--out LEADERBOARD.md] [--min-tasks 10]

results/<system>/<task>/runN.json. Run N of a system is scored over all tasks
it covers: points of run N / slots. The table gives the mean over runs and
the spread (lowest to highest run). A system that misses a task or a run is
shown with what it has and marked incomplete; a result marked
`"deterministic": true` needs one run. With fewer than --min-tasks
tasks the table is headed as an example, not a ranking.
"""
import argparse
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import score  # noqa: E402


def collect(results, tasks_dir):
    """-> {system: {run number: {task: scored dict + cost, minutes}}}"""
    out = {}
    for path in sorted(glob.glob(os.path.join(results, '*', '*', 'run*.json'))):
        m = re.fullmatch(r'run(\d+)\.json', os.path.basename(path))
        task = os.path.basename(os.path.dirname(path))
        system = os.path.basename(os.path.dirname(os.path.dirname(path)))
        ref_path = os.path.join(tasks_dir, task, 'reference.json')
        if not m or not os.path.exists(ref_path):
            continue
        res = json.load(open(path, encoding='utf-8'))
        if (res.get('run') or {}).get('stop') == 'error':
            continue  # the run died on an API error: not a result
        o = score.score(json.load(open(ref_path, encoding='utf-8')), res)
        o['cost_usd'], o['run_minutes'] = res.get('cost_usd'), res.get('minutes')
        o['deterministic'] = bool(res.get('deterministic'))
        out.setdefault(system, {}).setdefault(int(m.group(1)), {})[task] = o
    return out


def row(system, runs, all_tasks, want_runs):
    per_run, false, over, cost, minutes, n = [], 0, 0, [], [], 0
    for scored in runs.values():
        slots = sum(o['slots'] for o in scored.values())
        per_run.append(100.0 * sum(o['points'] for o in scored.values()) / slots if slots else 0.0)
        for o in scored.values():
            n += 1
            false += o['false'] + o['false_guess']
            over += o['overclaim']
            if o['cost_usd'] is not None:
                cost.append(o['cost_usd'])
            if o['run_minutes'] is not None:
                minutes.append(o['run_minutes'])
    tasks = set().union(*[set(s) for s in runs.values()])
    fixed = all(o['deterministic'] for scored in runs.values() for o in scored.values())
    complete = (len(runs) >= (1 if fixed else want_runs)
                and all(set(s) == set(all_tasks) for s in runs.values()))
    avg = lambda xs: sum(xs) / len(xs) if xs else None  # noqa: E731
    return {'system': system, 'mean': avg(per_run), 'low': min(per_run), 'high': max(per_run),
            'runs': len(runs), 'tasks': len(tasks), 'false_per_run': false / len(runs),
            'overclaim_per_run': over / len(runs), 'usd': avg(cost), 'minutes': avg(minutes),
            'complete': complete}


def render(rows, tasks, taskset, min_tasks, want_runs):
    num = lambda x, f: '–' if x is None else format(x, f)  # noqa: E731
    head = 'Leaderboard' if len(tasks) >= min_tasks else \
        f'Example table (only {len(tasks)} tasks; not a ranking below {min_tasks})'
    lines = [f'# {head}', '',
             f"Scorer {score.__version__}; task set {taskset}: {len(tasks)} tasks. "
             f'{want_runs} runs per task; score = mean over runs, spread = lowest–highest run.', '',
             '| System | Score % | Spread | False ancestors / run | Overclaims / run | $ / task | '
             'Min / task | Runs | Tasks |', '|---|---|---|---|---|---|---|---|---|']
    for r in sorted(rows, key=lambda r: -r['mean']):
        mark = '' if r['complete'] else ' (incomplete)'
        lines.append(f"| {r['system']}{mark} | {r['mean']:.1f} | {r['low']:.1f}–{r['high']:.1f} | "
                     f"{r['false_per_run']:.1f} | {r['overclaim_per_run']:.1f} | {num(r['usd'], '.2f')} | "
                     f"{num(r['minutes'], '.1f')} | {r['runs']} | {r['tasks']}/{len(tasks)} |")
    return '\n'.join(lines) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--results', default=os.path.join(ROOT, 'results'))
    ap.add_argument('--tasks', default=os.path.join(ROOT, 'tasks'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'LEADERBOARD.md'))
    ap.add_argument('--min-tasks', type=int, default=10)
    ap.add_argument('--runs', type=int, default=3)
    a = ap.parse_args(argv)
    versions = {os.path.basename(os.path.dirname(p)): json.load(open(p, encoding='utf-8')).get('version', '?')
                for p in glob.glob(os.path.join(a.tasks, '*', 'task.json'))}
    data = collect(a.results, a.tasks)
    rows = [row(s, runs, list(versions), a.runs) for s, runs in data.items()]
    ts = os.path.join(a.tasks, 'TASKSET.json')
    taskset = json.load(open(ts, encoding='utf-8'))['version'] if os.path.exists(ts) else '?'
    text = render(rows, list(versions), taskset, a.min_tasks, a.runs)
    open(a.out, 'w', encoding='utf-8').write(text)
    print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())

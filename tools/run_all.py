"""Run the simple agent for every model, task and run number that has no result yet.

Usage:
  python tools/run_all.py models.json --volumes DIR --max-total-usd 50 --dry-run
  python tools/run_all.py models.json --volumes DIR --max-total-usd 50 [--runs 3] [--task ID ...]

models.json: a list of
  {"name": "gpt-x", "provider": "openai", "model": "gpt-x", "max_usd": 2.5,
   "price": "2.5,0.25,15", "max_steps": 60, "effort": null, "base_url": null, "api_key_env": null}
`name` is the folder under results/. `max_usd` is the hard limit of one run.

Results: results/<name>/<task>/runN.json (+ .log.jsonl). A result that exists
is never run again, unless it ended in an API error. --max-total-usd is a hard limit of this invocation: a
run starts only if the money spent so far plus its own limit fits.
--volumes DIR holds <volume id>/NNNN.jpg for every task (tools/fetch_volumes.py).
"""
import argparse
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def finished(out):
    """A result exists and is not a run that died on an API error (those are run again)."""
    if not os.path.exists(out):
        return False
    return (json.load(open(out, encoding='utf-8')).get('run') or {}).get('stop') != 'error'


def plan(models, tasks, runs, results):
    """-> [(model, task id, run number, out path)] still to do, run 1 of everything first."""
    todo = []
    for n in range(1, runs + 1):
        for task in tasks:
            for m in models:
                out = os.path.join(results, m['name'], task, f'run{n}.json')
                if not finished(out):
                    todo.append((m, task, n, out))
    return todo


def command(m, task_path, volumes, out, keys_file):
    cmd = [sys.executable, os.path.join(ROOT, 'agents', 'simple_agent.py'), task_path,
           '--volumes', volumes, '--out', out, '--provider', m['provider'], '--model', m['model'],
           '--max-usd', str(m['max_usd']), '--max-steps', str(m.get('max_steps', 60))]
    for key in ('price', 'effort', 'thinking', 'base_url', 'api_key_env'):
        if m.get(key):
            cmd += ['--' + key.replace('_', '-'), str(m[key])]
    if keys_file:
        cmd += ['--keys-file', keys_file]
    return cmd


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('models', help='models.json')
    ap.add_argument('--volumes', required=True)
    ap.add_argument('--max-total-usd', type=float, required=True)
    ap.add_argument('--runs', type=int, default=3)
    ap.add_argument('--task', action='append', help='task id; repeat (default: all in tasks/)')
    ap.add_argument('--results', default=os.path.join(ROOT, 'results'))
    ap.add_argument('--keys-file')
    ap.add_argument('--dry-run', action='store_true', help='print the plan and its worst cost')
    a = ap.parse_args(argv)
    models = json.load(open(a.models, encoding='utf-8'))
    for m in models:
        if not (isinstance(m.get('max_usd'), (int, float)) and m['max_usd'] > 0):
            print(f"ERROR: model {m.get('name')} has no max_usd")
            return 2
    tasks = a.task or sorted(os.path.basename(os.path.dirname(p))
                             for p in glob.glob(os.path.join(ROOT, 'tasks', '*', 'task.json')))
    todo = plan(models, tasks, a.runs, a.results)
    worst = sum(m['max_usd'] for m, *_ in todo)
    print(f'{len(todo)} runs to do, worst cost ${worst:.2f}, limit of this invocation ${a.max_total_usd:.2f}')
    if a.dry_run:
        for m, task, n, out in todo:
            print(f"  {m['name']:<28} {task:<20} run{n}  up to ${m['max_usd']}")
        return 0
    spent = 0.0
    for m, task, n, out in todo:
        if spent + m['max_usd'] > a.max_total_usd:
            print(f'STOP: ${spent:.2f} spent, the next run (up to ${m["max_usd"]}) would not fit '
                  f'${a.max_total_usd:.2f}')
            return 1
        print(f"== {m['name']} {task} run{n}", flush=True)
        subprocess.run(command(m, os.path.join(ROOT, 'tasks', task, 'task.json'), a.volumes, out,
                               a.keys_file))
        if os.path.exists(out):
            spent += json.load(open(out, encoding='utf-8')).get('cost_usd') or 0.0
        else:
            spent += m['max_usd']  # no result file: count the whole limit, to stay on the safe side
        print(f'   spent so far ${spent:.2f}', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())

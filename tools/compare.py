"""Compare systems on exactly the same tasks: COMPARE.md.

Usage: python tools/compare.py

A system enters a table only if it has at least one finished run on every task of that
table; its score is the mean over its runs of (points / ancestors) on those tasks. This is
the table to read when systems were run on different numbers of tasks.
"""
import glob, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import score  # noqa: E402

SETS = [('Six tasks of three places', ['ternivka-1', 'ternivka-3', 'ternivka-18', 'pushkarna-1', 'pushkarna-5', 'cherep-5']),
        ('23 tasks (the others ran instruction 1.0, codex-cli …_i1.1 ran 1.1)', ['cherep-1', 'cherep-2', 'cherep-3', 'cherep-4', 'cherep-5', 'cherep-6', 'pushkarna-1', 'pushkarna-2', 'pushkarna-3', 'pushkarna-4', 'pushkarna-5', 'pushkarna-6', 'pushkarna-7', 'ternivka-1', 'ternivka-2', 'ternivka-3', 'ternivka-4', 'ternivka-5', 'ternivka-7', 'ternivka-8', 'ternivka-11', 'ternivka-12', 'ternivka-18']),
        ('Five tasks (without cherep-5)', ['ternivka-1', 'ternivka-3', 'ternivka-18', 'pushkarna-1', 'pushkarna-5']),
        ('Three tasks, one per place', ['ternivka-1', 'pushkarna-5', 'cherep-5'])]


def load():
    data = {}
    for p in glob.glob(os.path.join(ROOT, 'results', '*', '*', 'run*.json')):
        r = json.load(open(p, encoding='utf-8'))
        if (r.get('run') or {}).get('stop') in ('error', 'rejected by the audit') or r.get('deterministic'):
            continue
        ref = os.path.join(ROOT, 'tasks', r['task'], 'reference.json')
        if not os.path.exists(ref):
            continue
        o = score.score(json.load(open(ref, encoding='utf-8')), r)
        name = os.path.basename(os.path.dirname(os.path.dirname(p)))
        data.setdefault(name, {}).setdefault(r['task'], []).append((o, r))
    return data


def table(title, tasks, data):
    rows = []
    for name, by in data.items():
        if not all(t in by for t in tasks):
            continue
        slots = sum(by[t][0][0]['slots'] for t in tasks)
        pts = sum(sum(o['points'] for o, _ in by[t]) / len(by[t]) for t in tasks)
        wrong = sum(sum(o['false'] + o['false_guess'] for o, _ in by[t]) / len(by[t]) for t in tasks)
        over = sum(sum(o['overclaim'] for o, _ in by[t]) / len(by[t]) for t in tasks)
        costs = [r.get('cost_usd') for t in tasks for _, r in by[t] if r.get('cost_usd') is not None]
        mins = [r.get('minutes') for t in tasks for _, r in by[t] if r.get('minutes') is not None]
        runs = min(len(by[t]) for t in tasks)
        audit = {str((r.get('run') or {}).get('audit') or '') for t in tasks for _, r in by[t]}
        note = 'no log' if any(a.startswith('no log') for a in audit) else 'log checked' if any(a in ('clean', 'offline') or a.startswith('catalogue') for a in audit) else ''
        rows.append((100 * pts / slots, name, wrong, over, sum(costs) / len(costs) if costs else None,
                     sum(mins) / len(mins) if mins else None, runs, note))
    f = lambda v, d: '–' if v is None else format(v, f'.{d}f')  # noqa: E731
    out = [f'## {title}', '', ', '.join(tasks) + f' ({sum(1 for _ in tasks)} tasks).', '',
           '| System | Score % | Wrong ancestors | Overclaims | $ / task | Min / task | Runs | Offline check |', '|---|---|---|---|---|---|---|---|']
    for s, name, wrong, over, usd, mins, runs, note in sorted(rows, reverse=True):
        out.append(f'| {name} | {s:.1f} | {wrong:.1f} | {over:.1f} | {f(usd, 2)} | {f(mins, 1)} | {runs} | {note} |')
    return '\n'.join(out) + '\n'


def main():
    data = load()
    text = ('# Same tasks, every system\n\nScores of systems that ran the very same tasks. Cost of subscription runs is what the tokens '
            'would cost through the API. `simple-agent_*` is the benchmark\'s own agent with one model.\n\n'
            + '\n'.join(table(t, tasks, data) for t, tasks in SETS))
    open(os.path.join(ROOT, 'COMPARE.md'), 'w', encoding='utf-8', newline='\n').write(text)
    print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())

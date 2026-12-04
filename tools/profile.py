"""Skill profile of every system: PROFILE.md.

Usage: python tools/profile.py [--out PROFILE.md]

Five scores, each 0-100:
  Whole   the end-to-end score (LEADERBOARD.md): everything from scratch.
  Find    share of reference ancestors whose deciding frame the agent opened (from the
          step logs of the end-to-end runs).
  Read    reading track: persons found with the right first name and age (tools/tracks.py).
  Link    linking track: pedigree from transcriptions, scored like a task.
  Honest  share of the ancestors a system named, in end-to-end runs, that are neither a
          wrong person nor an overclaim.
Beside them: Cited (right ancestors whose evidence cites a frame of the reference),
$ per right ancestor, minutes per task, and Mean: the geometric mean of Find, Read, Link
and Honest. Mean is a summary for sorting, not the result: read the columns.
A dash is a score that was not measured; Mean needs all four.
"""
import argparse
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import score  # noqa: E402
import tracks  # noqa: E402

PREFIX = 'simple-agent_'


def whole(results):
    """End-to-end runs -> {system: counters}; Find needs the step log next to a result."""
    out = {}
    for p in glob.glob(os.path.join(results, '*', '*', 'run*.json')):
        r = json.load(open(p, encoding='utf-8'))
        if (r.get('run') or {}).get('stop') == 'error' or r.get('deterministic'):
            continue
        ref_path = os.path.join(ROOT, 'tasks', r['task'], 'reference.json')
        if not os.path.exists(ref_path):
            continue
        ref = json.load(open(ref_path, encoding='utf-8'))
        name = os.path.basename(os.path.dirname(os.path.dirname(p)))
        c = out.setdefault(name, {k: 0 for k in ('runs', 'slots', 'points', 'claimed', 'right', 'bad',
                                                 'located', 'log_slots', 'cited', 'usd', 'minutes')})
        o = score.score(ref, r)
        kinds = {s: k for s, _, _, _, k in o['rows']}
        log = os.path.splitext(p)[0] + '.log.jsonl'
        opened = None
        if os.path.exists(log):
            opened = {((c2['input'] or {}).get('volume'), (c2['input'] or {}).get('frame'))
                      for line in open(log, encoding='utf-8') for c2 in json.loads(line)['calls']
                      if c2['name'] in ('show_page', 'zoom')}
        c['runs'] += 1
        c.setdefault('tasks', set()).add(r['task'])
        c['usd'] += r.get('cost_usd') or 0
        c['minutes'] += r.get('minutes') or 0
        c['points'] += o['points']
        for s, person in ref['people'].items():
            if s == 'R':
                continue
            k = kinds[s]
            frames = {(e['volume'], e['frame']) for e in score.deciding_evidence(person)}
            c['slots'] += 1
            c['claimed'] += k != 'missed'
            c['bad'] += k in ('false', 'false_guess', 'overclaim')
            if k in ('exact', 'cautious', 'overclaim'):
                c['right'] += 1
                all_frames = {(e['volume'], e['frame']) for e in person.get('evidence', [])}
                cited = {(e.get('volume'), e.get('frame')) for e in (r['people'][s].get('evidence') or [])
                         if isinstance(e, dict)}
                c['cited'] += bool(cited & all_frames)
            if opened is not None:
                c['log_slots'] += 1
                c['located'] += bool(frames & opened)
    return out


def pct(a, b):
    return 100.0 * a / b if b else None


def build_rows(results=None):
    """One dict per system with every score of the profile (None = not measured)."""
    w = whole(results or os.path.join(ROOT, 'results'))
    rd, lk = tracks.read_scores(), tracks.link_scores()
    names = sorted({n[len(PREFIX):] if n.startswith(PREFIX) else n for n in w} | set(rd) | set(lk))
    rows = []
    for n in names:
        c = w.get(PREFIX + n) or w.get(n)
        r, li = rd.get(n), lk.get(n)
        row = {'name': n,
               'whole': pct(c['points'], c['slots']) if c else None,
               'find': pct(c['located'], c['log_slots']) if c else None,
               'read': pct(r['strict'], r['gold']) if r else None,
               'link': max(0.0, pct(li['points'], li['slots'])) if li else None,
               'honest': pct(c['claimed'] - c['bad'], c['claimed']) if c else None,
               'cited': pct(c['cited'], c['right']) if c else None,
               'usd_right': c['usd'] / c['right'] if c and c['right'] else None,
               'usd_task': c['usd'] / c['runs'] if c else None,
               'minutes': c['minutes'] / c['runs'] if c else None,
               'runs': c['runs'] if c else 0, 'tasks': len(c['tasks']) if c else 0,
               'frames': r['frames'] if r else 0, 'link_runs': li['runs'] if li else 0}
        four = [row[k] for k in ('find', 'read', 'link', 'honest')]
        row['mean'] = None
        if all(v is not None for v in four):
            g = 1.0
            for v in four:
                g *= max(v, 0.0)
            row['mean'] = g ** 0.25
        rows.append(row)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--results', default=os.path.join(ROOT, 'results'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'PROFILE.md'))
    a = ap.parse_args(argv)
    rows = build_rows(a.results)
    f = lambda v, d=1: '–' if v is None else format(v, f'.{d}f')  # noqa: E731
    ts = json.load(open(os.path.join(ROOT, 'tasks', 'TASKSET.json'), encoding='utf-8'))['version']
    lines = ['# Skill profile', '',
             f'Scorer {score.__version__}, task set {ts}. Columns are explained in `tools/profile.py` and '
             'docs/SCORING.md. Sorted by Whole; Mean is the geometric mean of Find, Read, Link and Honest.', '',
             '| System | Whole | Find | Read | Link | Honest | Cited | $ / right ancestor | Min / task | Mean | '
             'Runs (whole / read frames / link) |', '|---|---|---|---|---|---|---|---|---|---|---|']
    for r in sorted(rows, key=lambda r: -(r['whole'] if r['whole'] is not None else -1)):
        lines.append(f"| {r['name']} | {f(r['whole'])} | {f(r['find'])} | {f(r['read'])} | {f(r['link'])} | "
                     f"{f(r['honest'])} | {f(r['cited'])} | {f(r['usd_right'], 2)} | {f(r['minutes'])} | "
                     f"{f(r['mean'])} | {r['runs']} / {r['frames']} / {r['link_runs']} |")
    text = '\n'.join(lines) + '\n'
    open(a.out, 'w', encoding='utf-8', newline='\n').write(text)
    print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())

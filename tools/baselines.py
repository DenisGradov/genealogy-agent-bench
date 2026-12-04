"""Write the two floor baselines into results/: an empty answer and "questionnaire only".

Usage: python tools/baselines.py [--results DIR]

baseline-empty: no ancestors. baseline-questionnaire: the father's first name
taken from the root's patronymic, `likely`, no books opened. Neither looks at
a reference. Both are deterministic, so one run is written.
"""
import argparse
import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A_NAMES = {'никит': 'Никита', 'фом': 'Фома', 'кузьм': 'Кузьма', 'лук': 'Лука', 'савв': 'Савва',
           'сав': 'Савва', 'иль': 'Илья', 'ил': 'Илья'}


def father_from_patronymic(p):
    """Григорьев -> Григорий, Андреев -> Андрей, Яковлев -> Яков, Иванович -> Иван, Никитович -> Никита."""
    w = (p or '').strip().split()[0] if (p or '').strip() else ''
    low = w.lower().rstrip('ъ')
    for end in ('ович', 'евич', 'ич', 'ов', 'ев', 'ин'):
        if low.endswith(end) and len(low) - len(end) >= 2:
            stem = low[:-len(end)]
            break
    else:
        return ''
    if stem in A_NAMES:
        return A_NAMES[stem]
    if end in ('евич', 'ев'):
        if stem.endswith('ь'):
            stem = stem[:-1] + 'ий'      # Григорьев, Васильев
        elif stem.endswith('вл'):
            stem = stem[:-1]             # Яковлев
        elif stem[-1] in 'аеи':
            stem += 'й'                  # Андреев, Николаев
    return stem.capitalize()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--results', default=os.path.join(ROOT, 'results'))
    a = ap.parse_args(argv)
    for path in sorted(glob.glob(os.path.join(ROOT, 'tasks', '*', 'task.json'))):
        task = json.load(open(path, encoding='utf-8'))
        father = father_from_patronymic(task['root'].get('patronymic'))
        answers = {'baseline-empty': {},
                   'baseline-questionnaire': {'F': {'given': father, 'status': 'likely'}} if father else {}}
        for name, people in answers.items():
            d = os.path.join(a.results, name, task['task'])
            os.makedirs(d, exist_ok=True)
            json.dump({'task': task['task'], 'system': name, 'deterministic': True,
                       'cost_usd': 0, 'minutes': 0,
                       'people': people}, open(os.path.join(d, 'run1.json'), 'w', encoding='utf-8'),
                      ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

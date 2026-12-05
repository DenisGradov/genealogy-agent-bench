"""Refresh the results block of README.md and README.uk.md from the stored results.

Usage: python tools/readme_results.py     (run tools/profile.py and tools/charts.py first)

Rewrites what stands between <!-- results:start --> and <!-- results:end -->: versions,
the date of the latest run, what was measured, the table and the charts.
"""
import datetime
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import profile as prof  # noqa: E402
import score  # noqa: E402

START, END = '<!-- results:start -->', '<!-- results:end -->'
TEXT = {
    'en': {'head': '| Scorer | Task set | Tasks | Latest run | End-to-end runs | Reading frames | Linking runs |',
           'cols': '| System | Whole | Find | Read | Link | Honest | $ / right ancestor |',
           'note': 'A dash: not measured or too few runs (fewer than 3 end-to-end runs, the 21 common frames, all 31 linking tasks). '
                   'Every model ran at its API default effort (GPT-5.4 answers without reasoning at its default). Full table: [PROFILE.md](PROFILE.md). '
                   '¹ One run per task instead of three: the number moves by a few points between runs.',
           'instr': 'All runs here used instruction 1.0, which did not yet state that no ancestor is proved more firmly than '
                    'the link below; the strongest systems lost 2 to 8 points to it ([CHANGELOG.md](CHANGELOG.md)).',
           'same': 'Systems run on a few tasks only (engines, coding agents) are compared on exactly the same tasks:',
           'same_more': 'More such tables: [COMPARE.md](COMPARE.md).',
           'charts': [('whole', 'End-to-end score per system'), ('profile', 'Skill profile'),
                      ('cost', 'Score against cost'), ('generations', 'Reading and linking by model generation')]},
    'uk': {'head': "| Лічильник | Набір завдань | Завдань | Останній прогін | Прогонів «цілком» | Сторінок читання | Прогонів пов'язування |",
           'cols': "| Система | Whole (цілком) | Find (знайти) | Read (прочитати) | Link (пов'язати) | Honest (чесність) | $ за правильного предка |",
           'note': 'Прочерк: не виміряно або мало прогонів (менше 3 прогонів «цілком», не всі 21 спільна сторінка, не всі 31 завдання '
                   "пов'язування). Кожна модель ішла із зусиллям API за замовчуванням (GPT-5.4 при ньому відповідає без міркування). "
                   'Повна таблиця: [PROFILE.md](PROFILE.md). '
                   '¹ Один прогін на завдання замість трьох: число змінюється на кілька пунктів від прогону до прогону.',
           'instr': 'Усі прогони тут ішли з інструкцією 1.0, де ще не було правила «жоден предок не доведений міцніше за ланку '
                    'під ним»; найсильніші системи втратили на цьому від 2 до 8 пунктів ([CHANGELOG.md](CHANGELOG.md)).',
           'same': 'Системи, що пройшли лише кілька завдань (рушії, агенти для коду), порівнюються строго на тих самих завданнях:',
           'same_more': 'Інші такі таблиці: [COMPARE.md](COMPARE.md).',
           'charts': [('whole', 'Бал «цілком» за системами'), ('profile', 'Профіль навичок'),
                      ('cost', 'Бал і ціна'), ('generations', "Читання і пов'язування за поколіннями моделей")]},
}
NEED = {'whole': ('runs', 3), 'find': ('runs', 3), 'honest': ('runs', 3), 'read': ('frames', 21), 'link': ('link_runs', 31)}


def cell(r, k, digits=1):
    field, n = NEED.get(k, ('runs', 3))
    if k in ('whole', 'find', 'honest') and r.get('tasks', 0) < 25:
        return '–'      # end-to-end on a few tasks only: see COMPARE.md, where the tasks are the same
    if r[k] is None or r[field] < n:
        return '–'
    once = k in ('whole', 'find', 'honest') and r['runs'] < 3 * r.get('tasks', 0)
    return format(r[k], f'.{digits}f') + ('¹' if once else '')


def block(lang):
    t = TEXT[lang]
    rows = [r for r in prof.build_rows() if not r['name'].startswith('baseline')]
    ts = json.load(open(os.path.join(ROOT, 'tasks', 'TASKSET.json'), encoding='utf-8'))
    files = (glob.glob(os.path.join(ROOT, 'results', '*', '*', 'run*.json'))
             + glob.glob(os.path.join(ROOT, 'tracks_results', '*', '*', '*.json'))
             + glob.glob(os.path.join(ROOT, 'tracks_results', 'link', '*', '*', '*.json')))
    day = datetime.date.fromtimestamp(max(os.path.getmtime(f) for f in files)).isoformat() if files else '–'
    out = [START, '', t['head'], '|---|---|---|---|---|---|---|',
           f"| {score.__version__} | {ts['version']} | {len(ts['tasks'])} | {day} | {sum(r['runs'] for r in rows)} | "
           f"{sum(r['frames'] for r in rows)} | {sum(r['link_runs'] for r in rows)} |", '',
           t['cols'], '|---|---|---|---|---|---|---|']
    shown = [r for r in rows if any(cell(r, k) != '–' for k in ('whole', 'read', 'link'))]
    for r in sorted(shown, key=lambda r: (-(r['whole'] if cell(r, 'whole') != '–' else -1), -(r['read'] or 0))):
        usd = '–' if r['usd_right'] is None or r['runs'] < 3 or r.get('tasks', 0) < 25 else format(r['usd_right'], '.2f')
        out.append(f"| {r['name']} | {cell(r, 'whole')} | {cell(r, 'find')} | {cell(r, 'read')} | {cell(r, 'link')} | "
                   f"{cell(r, 'honest')} | {usd} |")
    out += ['', t['note'], '', t['instr'], '']
    cmp_path = os.path.join(ROOT, 'COMPARE.md')
    if os.path.exists(cmp_path):
        c = open(cmp_path, encoding='utf-8').read()
        i = c.find('## ')
        j = c.find('## ', i + 3)
        head, _, rest = c[i:j].strip().partition('\n')
        out += [t['same'], '', '**' + head.replace('## ', '') + '**', rest.strip(), '', t['same_more'], '']
    for name, alt in t['charts']:
        if os.path.exists(os.path.join(ROOT, 'charts', name + '.png')):
            out += [f'![{alt}](charts/{name}.png)', '']
    return '\n'.join(out + [END])


def main():
    for lang, path in (('en', 'README.md'), ('uk', 'README.uk.md')):
        p = os.path.join(ROOT, path)
        s = open(p, encoding='utf-8').read()
        if START not in s or END not in s:
            print(f'{path}: no results block markers')
            return 1
        s = s[:s.index(START)] + block(lang) + s[s.index(END) + len(END):]
        open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print(block('en'))
    return 0


if __name__ == '__main__':
    sys.exit(main())

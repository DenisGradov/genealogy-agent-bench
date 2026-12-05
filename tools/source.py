"""Source track (experimental): which files of an archive catalogue should be opened for a person.

The end-to-end task hands the system the right volumes. This track measures the step before that, without
the network: the system gets a frozen catalogue (titles of the files of one archive inventory, as published
on Wikimedia Commons) and a person, and names the files in which the family is likely to be recorded.

    python tools/source.py fetch                      titles from Commons into tracks/source/catalog/ (polite, metadata only)
    python tools/source.py label                      positives and known negatives into tracks/source/items.json
    python tools/source.py run MODELS.json --max-total-usd N [--runs N] [--keys-file F]
    python tools/source.py score

Labels. Positive: the files the task's reference was built from (the family is known to be there); for the
village questions of tracks/source/villages.json, the files whose title names the village and the estate. Negative:
files known not to be the place to look, by a rule on the title (another uezd, another named place, another
estate, a volume for villages of other letters); where two uploads share one number, both titles must say so. Everything else is not judged: nobody has read those files.
Score of one answer = share of the positives named x share of the answer that is not negative; an id that is
not in the catalogue counts as negative. Only the first 80 ids of an answer are read.
"""
import argparse
import collections
import concurrent.futures
import datetime
import glob
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
DIR = os.path.join(ROOT, 'tracks', 'source')
OUT = os.path.join(ROOT, 'tracks_results', 'source')
MAX_FILES, MAX_OUT = 80, 32000
ARCH = {'ДАКО': 'DAKO', 'ДАХО': 'DAKhO', 'ДАХмО': 'DAKhmO'}
CATALOGS = {'DAKO_280-2': 'ДАКО 280-2-', 'DAKhO_31-141': 'ДАХО 31-141-', 'DAKhmO_315-1': 'ДАХмО 315-1-'}
UK = 'абвгґдеєжзиіїйклмнопрстуфхцчшщьюя'
SYSTEM = f"""You are a genealogist deciding which archive files to open.

You get the catalogue of one archive inventory, one file per line as `id | title` (titles are in Ukrainian or
Russian, as the archive wrote them), and one person. Name the files of this catalogue in which this person's
family (the person, the parents and the ancestors further back) is likely to be recorded.

- Most useful first, at most {MAX_FILES} files. Use the ids exactly as they stand in the catalogue.
- A title says little. Where several parts or books of one census or one year could hold the family and the
  titles do not tell which, list them all.
- Do not list files of another district (uezd), of another named town or village, of another estate than the
  person's, or a volume for villages of other letters of the alphabet.

How the answer is scored: the share of the files known to hold the family that you named, multiplied by the
share of your list that is not known to be a wrong place to look.

Answer with JSON only: {{"files": ["<id>", "<id>", ...]}}"""


def fetch():
    import requests
    import fetch_volumes as fv
    s = requests.Session()
    s.headers['User-Agent'] = fv.USER_AGENT
    os.makedirs(os.path.join(DIR, 'catalog'), exist_ok=True)
    for cat, prefix in CATALOGS.items():
        by, cont = collections.OrderedDict(), {}
        while True:
            r = s.get('https://commons.wikimedia.org/w/api.php', timeout=60, params={
                'action': 'query', 'list': 'allimages', 'aiprefix': prefix, 'ailimit': 500, 'format': 'json', 'maxlag': 5, **cont})
            if r.status_code == 429 or 'Retry-After' in r.headers:
                time.sleep(int(r.headers.get('Retry-After', 10)) + 1)
                continue
            r.raise_for_status()
            j = r.json()
            if 'error' in j:
                time.sleep(10)
                continue
            for x in j['query']['allimages']:
                title = re.sub(r'\.pdf$', '', x['name'].replace('_', ' '))
                m = re.match(r'(ДАКО|ДАХО|ДАХмО) (\d+-\d+-[0-9А-Яа-яA-Za-z]+)', title)
                if m:
                    by.setdefault(f'{ARCH[m.group(1)]}_{m.group(2)}', []).append(title)
            cont = j.get('continue') or {}
            time.sleep(1.5)
            if not cont:
                break
        json.dump({'catalog': cat, 'source': f'Wikimedia Commons, files whose title starts with «{prefix}»',
                   'fetched': datetime.date.today().isoformat(),
                   'entries': [{'id': i, 'titles': t} for i, t in by.items()]},
                  open(os.path.join(DIR, 'catalog', cat + '.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0)
        print(cat, len(by), 'files')


# ---------- labels: one rule per place; a title is negative only when the rule is sure ----------

def _named_place(t, ours):
    """The title is about one named town or village that is not ours."""
    m = re.search(r"(?:\b[сдмх]\. ?|\b(?:села|містечка|міста|слободи|хутора|м-ка) )([А-ЯІЇЄҐ][А-Яа-яіїєґІЇЄҐ'’-]+)", t)
    return bool(m) and not any(o in t.lower() for o in ours)


def rule_ternivka(t):
    low = t.lower()
    if _named_place(t, ('тернівк', 'терновк')):
        return 'neg'
    if 'черкаськ' not in low:
        return 'neg' if re.search(r'повіт|уезд', low) else None
    if re.search(r'поміщи|поміщі|всіх стан|граф|княз|княж|селян і міщан|міщан і селян|ревізькі казки черкаського', low):
        return None
    if re.search(r'селян', re.sub(r'(старостин\w*|державн\w*|казенн\w*) (селян|поселян)', '', low)):
        return None                        # peasants with no other estate named: could be ours
    if re.search(r'шляхт|старостин|купц|міщан|євре|державн|казенн|нижних чинов|священнослуж|дворян|однодвор|солда'
                 r'|землевласник|вільних люд|громадян', low):
        return 'neg'                       # another estate than a landlord's peasant
    return None


NEAR = ('охтир', 'ахтир', 'миропіл', 'миропол', 'краснокут', 'богодух', 'лебедин', 'сумськ', 'білопіл', 'золочів',
        'недригайл', 'валків')
FAR = ('ізюм', 'старобіл', "куп'ян", 'купян', 'зміїв', 'чугуїв', 'вовчан', 'харківського повіт')


def rule_pushkarna(t):
    low = t.lower()
    if any(k in low for k in NEAR):
        return None
    return 'neg' if any(k in low for k in FAR) else None      # uezds on the other side of the guberniya


def rule_cherep(t):
    low = t.lower()
    if 'черепашин' in low:
        return None
    vin = 'вінниц' in low or 'винниц' in low
    if re.search(r'повіт|уезд', low) and not vin:
        return 'neg'
    if _named_place(t, ('черепашин',)):
        return 'neg'
    m = re.search(r'[Сс]ела ([А-ЯІЇЄҐ])\s*[-–]\s*([А-ЯІЇЄҐ])', t)
    if m and vin:
        a, b = UK.index(m.group(1).lower()), UK.index(m.group(2).lower())
        if a <= b and not a <= UK.index('ч') <= b:
            return 'neg'                   # a volume for villages of other letters
    return None


def _uezd_wide(t, v):
    """A church book of the whole uezd of the question (or the part for the village's letters), laity, nothing else named."""
    low = t.lower()
    m = re.search(r"(метричн|сповід)[^.]*?церков (\S+) (?:повіту|уезда)(.*)$", low)
    if not m or not any(u in m.group(2) for u in v['uezd']) or re.search(r'церковнослуж|духовен|клір', low):
        return False
    tail = m.group(3).strip(' .')
    if not tail or re.fullmatch(r'(частина|том|книга) \d+', tail):
        return True
    r = re.fullmatch(r'села ([а-яіїєґ])\s*[-–]\s*([а-яіїєґ])', tail)
    if not r:
        return False
    a, b, c = UK.index(r.group(1)), UK.index(r.group(2)), UK.index(v['ours'][0][0])
    return a <= c <= b


def rule_village(t, v):
    """A village question (tracks/source/villages.json): the files of the village itself are labelled by hand there;
    this rule adds what is surely elsewhere: another uezd, another named place, villages of other letters."""
    low = t.lower()
    if any(o in low for o in v['ours']):
        return None
    if re.search(r'повіт|уезд', low) and not any(u in low for u in v['uezd']):
        return 'neg'
    if _named_place(t, v['ours']):
        return 'neg'
    m = re.search(r'[Сс]ела ([А-ЯІЇЄҐ])\s*[-–]\s*([А-ЯІЇЄҐ])', t)
    if m:
        a, b, c = UK.index(m.group(1).lower()), UK.index(m.group(2).lower()), UK.index(v['ours'][0][0])
        if a <= b and not a <= c <= b:
            return 'neg'
    return None


PLACES = {'ternivka': ('DAKO_280-2', rule_ternivka), 'pushkarna': ('DAKhO_31-141', rule_pushkarna),
          'cherep': ('DAKhmO_315-1', rule_cherep)}


def catalog(name):
    return json.load(open(os.path.join(DIR, 'catalog', name + '.json'), encoding='utf-8'))['entries']


def label():
    items = []
    for place, (cat, rule) in PLACES.items():
        entries = catalog(cat)
        ids = {e['id'] for e in entries}
        pos = set()
        tasks = sorted(glob.glob(os.path.join(ROOT, 'tasks', place + '-*', 'task.json')),
                       key=lambda p: int(re.search(r'-(\d+)[\\/]task', p).group(1)))
        for p in tasks:
            pos |= {v['id'] for v in json.load(open(p, encoding='utf-8'))['volumes']}
        missing = sorted(pos - ids)
        assert not missing, f'{place}: positives not in the catalogue: {missing}'
        neg = sorted(e['id'] for e in entries if e['id'] not in pos and all(rule(t) == 'neg' for t in e['titles']))
        task = json.load(open(tasks[0], encoding='utf-8'))
        items.append({'id': place, 'task': task['task'], 'catalog': cat, 'root': task['root'],
                      'questionnaire': task['questionnaire'], 'positives': sorted(pos), 'negatives': neg})
        print(place, 'catalogue', len(entries), 'positives', len(pos), 'negatives', len(neg), 'not judged', len(entries) - len(pos) - len(neg))
    for v in json.load(open(os.path.join(DIR, 'villages.json'), encoding='utf-8')):
        entries = catalog(v['catalog'])
        ids = {e['id'] for e in entries}
        fixed = set(v['positives']) | set(v['negatives']) | set(v.get('neutral', []))
        assert fixed <= ids, f"{v['id']}: not in the catalogue: {sorted(fixed - ids)}"
        neg = set(v['negatives']) | {e['id'] for e in entries
                                     if e['id'] not in fixed and all(rule_village(t, v) == 'neg' for t in e['titles'])}
        items.append({'id': v['id'], 'catalog': v['catalog'], 'root': v['root'], 'questionnaire': v['questionnaire'],
                      'positives': sorted(v['positives']), 'negatives': sorted(neg)})
        print(v['id'], 'catalogue', len(entries), 'positives', len(v['positives']), 'negatives', len(neg))
    # Questions that withhold the uezd: the files that name the village are taken out of the catalogue shown,
    # so the system has to know which uezd the village belonged to. The uezd is known from those hidden titles.
    qs = json.load(open(os.path.join(DIR, 'uezd_questions.json'), encoding='utf-8'))
    for cat in sorted({v['catalog'] for v in qs}):
        entries = catalog(cat)
        mine = [v for v in qs if v['catalog'] == cat]
        # shown: only the church books of whole uezds; nothing that names one of the villages asked about
        entries = [e for e in entries if re.search(r'метричн|сповід', e['titles'][0].lower())
                   and not _named_place(e['titles'][0], ())
                   and not any(o in t.lower() for t in e['titles'] for v in mine for o in v['ours'])]
        json.dump({'catalog': cat + '_uezd', 'source': f'{cat}: the church books of whole uezds only', 'entries': entries},
                  open(os.path.join(DIR, 'catalog', cat + '_uezd.json'), 'w', encoding='utf-8', newline=chr(10)), ensure_ascii=False, indent=0)
        for v in mine:
            pos, neg = [], []
            for e in entries:
                t, low = e['titles'][0], e['titles'][0].lower()
                y = re.search(r'\. (\d{4})', t)
                verdicts = [rule_village(x, v) for x in e['titles']]
                if all(x == 'neg' for x in verdicts):
                    neg.append(e['id'])
                elif (verdicts[0] is None and y and v['window'][0] <= int(y.group(1)) <= v['window'][1]
                      and _uezd_wide(t, v)):
                    pos.append(e['id'])
            assert len(pos) >= 2, (v['id'], pos)
            items.append({'id': v['id'], 'catalog': cat + '_uezd', 'kind': 'uezd withheld', 'root': v['root'], 'questionnaire': v['questionnaire'],
                          'positives': sorted(pos), 'negatives': sorted(neg)})
            print(v['id'], 'shown', len(entries), 'positives', len(pos), 'negatives', len(neg))
    json.dump(items, open(os.path.join(DIR, 'items.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)


# ---------- run and score ----------

def score_answer(item, files, known):
    files = [f for f in files if isinstance(f, str)][:MAX_FILES]
    files = list(dict.fromkeys(files))
    pos, neg = set(item['positives']), set(item['negatives'])
    hit = [f for f in files if f in pos]
    bad = [f for f in files if f in neg or f not in known]
    recall = len(hit) / len(pos)
    clean = 1 - len(bad) / len(files) if files else 0.0
    return {'score': round(100 * recall * clean, 1), 'recall': round(100 * recall, 1), 'clean': round(100 * clean, 1),
            'named': len(files), 'hit': len(hit), 'wrong': len(bad), 'missed': sorted(pos - set(hit))}


def run(a):
    import tracks as tr
    models = json.load(open(a.models, encoding='utf-8'))
    if a.keys_file:
        for line in open(a.keys_file, encoding='utf-8'):
            if '=' in line and not line.lstrip().startswith('#'):
                k, v = line.strip().split('=', 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    items = json.load(open(os.path.join(DIR, 'items.json'), encoding='utf-8'))
    if a.withheld:
        items = [it for it in items if it.get('kind')]
    budget = tr.Budget(a.max_total_usd)
    text = {}
    for it in items:
        hide = set(it.get('hide', []))
        text[it['id']] = 'Catalogue:\n' + '\n'.join(f"{e['id']} | {e['titles'][0]}" for e in catalog(it['catalog'])
                                                    if e['id'] not in hide)
    jobs = []
    for m in models:
        for n in range(1, a.runs + 1):
            for it in items:
                out = os.path.join(OUT, m['name'], it['id'], f'run{n}.json')
                if not os.path.exists(out) or json.load(open(out, encoding='utf-8')).get('error'):
                    jobs.append((m, it, out))

    jobs.sort(key=lambda j: (j[0]['name'], j[1]['catalog'], j[1]['id']))    # one catalogue in a row: the provider's cache is reused

    def one(job):
        m, it, out = job
        worst = m.get('max_usd_call', 1.0)
        if not budget.take(worst):
            return 'budget'
        ask = ('The person:\n' + json.dumps({'root': it['root'], 'questionnaire': it['questionnaire']}, ensure_ascii=False, indent=1)
               + '\nWhich files of the catalogue above should be opened for this family? JSON only.')
        cost, files, err, tokens, t0 = 0.0, [], None, {}, time.time()
        try:
            ans, cost, tokens = tr.call(m, SYSTEM, [('cached_text', text[it['id']]), ('text', ask)], MAX_OUT)
            res = tr.parse_json(ans)
            if res is None or not isinstance(res.get('files'), list):
                err = 'no JSON answer'
            else:
                files = res['files']
        except Exception as e:
            err, cost = f'{e.__class__.__name__}: {str(e)[:200]}', getattr(e, 'usd', 0.0)
        budget.give(worst, cost)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        json.dump({'item': it['id'], 'system': m['name'] + ' (source track)', 'cost_usd': round(cost, 5),
                   'minutes': round((time.time() - t0) / 60, 2), 'files': files, 'tokens': tokens, 'error': err},
                  open(out, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
        return err or 'ok'

    print(len(jobs), 'calls to do, limit $%.2f' % a.max_total_usd, flush=True)
    with concurrent.futures.ThreadPoolExecutor(a.threads) as ex:
        res = collections.Counter(ex.map(one, jobs))
    print('spent $%.2f; outcomes: %s' % (budget.spent, dict(res)))


def scores():
    items = {it['id']: it for it in json.load(open(os.path.join(DIR, 'items.json'), encoding='utf-8'))}
    known = {i: {e['id'] for e in catalog(it['catalog'])} - set(it.get('hide', [])) for i, it in items.items()}
    rows = {}
    for f in glob.glob(os.path.join(OUT, '*', '*', 'run*.json')):
        r = json.load(open(f, encoding='utf-8'))
        if r.get('error'):
            continue
        name = os.path.basename(os.path.dirname(os.path.dirname(f)))
        s = score_answer(items[r['item']], r['files'], known[r['item']])
        rows.setdefault(name, []).append({**s, 'item': r['item'], 'usd': r.get('cost_usd') or 0})
    out = []
    for name, rs in rows.items():
        per = collections.defaultdict(list)
        for r in rs:
            per[r['item']].append(r)
        mean = lambda k: sum(sum(x[k] for x in v) / len(v) for v in per.values()) / len(per)
        hard = [v for k, v in per.items() if items[k].get('kind')]
        out.append({'name': name, 'items': len(per), 'runs': len(rs), 'score': round(mean('score'), 1),
                    'no_uezd': round(sum(sum(x['score'] for x in v) / len(v) for v in hard) / len(hard), 1) if hard else None,
                    'no_uezd_items': len(hard),
                    'recall': round(mean('recall'), 1), 'clean': round(mean('clean'), 1), 'named': round(mean('named'), 1),
                    'usd': round(sum(r['usd'] for r in rs), 2),
                    'by_item': {k: round(sum(x['score'] for x in v) / len(v), 1) for k, v in sorted(per.items())}})
    return sorted(out, key=lambda r: -r['score'])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('cmd', choices=('fetch', 'label', 'run', 'score'))
    ap.add_argument('models', nargs='?')
    ap.add_argument('--max-total-usd', type=float)
    ap.add_argument('--runs', type=int, default=1)
    ap.add_argument('--threads', type=int, default=3)
    ap.add_argument('--keys-file')
    ap.add_argument('--withheld', action='store_true', help='run only the questions that withhold the uezd')
    a = ap.parse_args(argv)
    if a.cmd == 'fetch':
        fetch()
    elif a.cmd == 'label':
        label()
    elif a.cmd == 'run':
        if not a.models or a.max_total_usd is None:
            ap.error('run needs MODELS.json and --max-total-usd')
        run(a)
    else:
        for r in scores():
            print(f"source  {r['name']:28} score {r['score']:5.1f} %  found {r['recall']:5.1f} %  not wrong {r['clean']:5.1f} %  "
                  f"files named {r['named']:5.1f}  uezd withheld {r['no_uezd']} ({r['no_uezd_items']})  items {r['items']}  runs {r['runs']}  ${r['usd']:.2f}  {r['by_item']}")
    return 0


if __name__ == '__main__':
    sys.exit(main())

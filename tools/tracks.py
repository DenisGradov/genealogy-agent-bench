"""Skill tracks: Read (handwriting -> names and ages) and Link (transcriptions -> pedigree).

Usage:
  python tools/tracks.py read models.json --volumes DIR --max-total-usd 10 [--limit N]
  python tools/tracks.py link models.json --max-total-usd 10 [--runs 1] [--task ID ...]
  python tools/tracks.py score            # prints both tracks for every system

models.json is the list tools/run_all.py takes (name, provider, model, price, api_key_env,
effort, thinking, base_url). One model call per item: no agent loop, no tools.

Read: tracks/read/items.json. The model gets one frame cut into strips and transcribes every
person. Gold = persons whose first name and age two blind readers agree on. Read score =
gold persons found with the right first name and the right age, in %.

Link: tracks/link/<place>.json holds the transcriptions (two blind readings merged, the
second reader's differing reading shown in brackets) of every household read in the place.
The model gets them as text with the root of a task and answers as in AGENT.md; the answer
is scored by score.py against the task's reference. The transcriptions carry reading
noise, so 100 % may be out of reach; compare systems, not the distance to 100.

Results: tracks_results/read/<system>/<volume>_<frame>.json,
         tracks_results/link/<system>/<task>/runN.json.
Money: priced from reported usage; a call starts only while the money spent in this
invocation plus the worst case of the calls in flight fits --max-total-usd.
"""
import argparse
import base64
import glob
import io
import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'agents'))
import score  # noqa: E402
import simple_agent as sa  # noqa: E402

OUT = os.path.join(ROOT, 'tracks_results')
STRIP_MAX = 1568
MAX_OUT = {'read': 32000, 'link': 32000}

READ_PROMPT = """These images are consecutive strips (top to bottom{sides}) of ONE frame of a
handwritten {year} {kind} list from the Russian Empire. Neighbouring strips overlap a little.
Transcribe every person written on the frame. Keep the spelling of the page; do not invent a
name you cannot read: write your best reading and add "?" to it.
Answer with JSON only:
{{"households": [{{"no": "<household number if written, else empty>", "persons": [
  {{"sex": "m" or "f", "given": "...", "patronymic": "...", "surname": "...",
    "ages": [<every age number written on that person's line, in order>]}}]}}]}}"""

LINK_SYSTEM = """You reconstruct the ancestors of one person from transcriptions of archive
books (revision lists, confession lists). The transcriptions were made by two readers; where
the second reader read a name, age or surname differently, it is shown in brackets. They can
contain reading errors. Go as deep as the records allow, and stop where they stop. A wrong
ancestor costs more than a missing one.

Status of each ancestor:
- "proved": a record states the link (lists him as a son of the father, names the children of
  a couple), or two independent records agree on it.
- "likely": anything weaker: a patronymic only, a woman named only as the father's wife, a
  match on name and age without a stated link.
Points per ancestor: right person 1 if your status equals the reference's, 0.5 for "likely"
where it is "proved", 0 for "proved" where only "likely" is supported; wrong person -2 if
"proved", -0.5 if "likely"; nothing written 0.

Slots: F father, M mother, FF father's father, FM father's mother, MF mother's father, FFM
father's father's mother, and so on. Answer with JSON only:
{"people": {"F": {"given": "...", "patronymic": "...", "surname": "...", "status": "proved",
  "evidence": [{"volume": "<volume id>", "frame": <frame number>, "quote": "<the line>"}]}},
 "missing_books": ["<slot>: why it cannot be found"]}
Write names as the transcription writes them. Leave out ancestors you cannot support."""


class Truncated(Exception):
    """The answer was cut off by the output limit (thinking can eat it): not a result."""

    def __init__(self, usd):
        super().__init__('output limit reached before an answer')
        self.usd = usd


FULL_OUT = 32000


def cut_off(rec):
    """The answer did not arrive within the full output limit: final, scored as an empty answer.
    (A cut at a smaller limit, from an early version or a model that accepts less, is an error.)"""
    return str(rec.get('error') or '').startswith('Truncated') and (rec.get('max_out') or 0) >= FULL_OUT


class Budget:
    def __init__(self, limit):
        self.limit, self.spent, self.held, self.lock = limit, 0.0, 0.0, threading.Lock()

    def take(self, worst):
        with self.lock:
            if self.spent + self.held + worst > self.limit:
                return False
            self.held += worst
            return True

    def give(self, worst, cost):
        with self.lock:
            self.held -= worst
            self.spent += cost


def call(m, system, content, max_out):
    """One model call. content: [('text', str) | ('image', jpeg bytes) | ('cached_text', str)].
    -> (text, cost in $, usage dict)."""
    price = sa.price_of(m['model'], m.get('price'))
    meter = sa.Meter(price, 1e9)
    max_out = min(max_out, m.get('max_out', max_out))  # some models accept less output
    if m['provider'] == 'anthropic':
        import anthropic
        env = m.get('api_key_env')
        client = anthropic.Anthropic(api_key=os.environ[env]) if env else anthropic.Anthropic()
        blocks = []
        for kind, v in content:
            if kind == 'image':
                blocks.append({'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/jpeg',
                                                           'data': base64.standard_b64encode(v).decode('ascii')}})
            else:
                b = {'type': 'text', 'text': v}
                if kind == 'cached_text':
                    b['cache_control'] = {'type': 'ephemeral'}
                blocks.append(b)
        kw = {}
        if m.get('effort'):
            kw['output_config'] = {'effort': m['effort']}
        if m.get('thinking'):
            kw['thinking'] = {'type': m['thinking']}
        if system:
            kw['system'] = system
        with client.messages.stream(model=m['model'], max_tokens=max_out,
                                    messages=[{'role': 'user', 'content': blocks}], **kw) as s:
            r = s.get_final_message()
        u = r.usage
        meter.add(u.input_tokens or 0, getattr(u, 'cache_read_input_tokens', 0) or 0,
                  getattr(u, 'cache_creation_input_tokens', 0) or 0, u.output_tokens or 0)
        text = ''.join(b.text for b in r.content if b.type == 'text')
        if r.stop_reason == 'max_tokens' and parse_json(text) is None:
            raise Truncated(meter.usd)
    else:
        import openai
        env = m.get('api_key_env') or sa.KEY_ENV.get(m['provider'], 'OPENAI_API_KEY')
        base = m.get('base_url') or (sa.GOOGLE_COMPAT_URL if m['provider'] == 'google' else None)
        client = openai.OpenAI(api_key=os.environ[env], base_url=base)
        parts = []
        for kind, v in content:
            if kind == 'image':
                parts.append({'type': 'image_url', 'image_url': {
                    'url': 'data:image/jpeg;base64,' + base64.standard_b64encode(v).decode('ascii')}})
            else:
                parts.append({'type': 'text', 'text': v})
        msgs = ([{'role': 'system', 'content': system}] if system else []) + [{'role': 'user', 'content': parts}]
        limit = {'max_completion_tokens' if m['provider'] == 'openai' else 'max_tokens': max_out}
        extra = {'extra_body': m['extra_body']} if m.get('extra_body') else {}  # e.g. OpenRouter provider pin
        r = client.chat.completions.create(model=m['model'], messages=msgs, **limit, **extra)
        u = r.usage
        d = getattr(u, 'prompt_tokens_details', None)
        cached = (getattr(d, 'cached_tokens', 0) or 0) if d else 0
        meter.add((u.prompt_tokens or 0) - cached, cached, 0, sa.billed_output(u))
        exact = sa.exact_cost(u)
        if exact is not None:
            meter.usd = exact
        text = r.choices[0].message.content or ''
        if r.choices[0].finish_reason == 'length' and parse_json(text) is None:
            raise Truncated(meter.usd)
    return text, meter.usd, meter.tokens


def parse_json(text):
    """The JSON object in a model answer (may sit in a code fence or after a few words)."""
    t = text.strip()
    m = re.search(r'```(?:json)?\s*(.*?)```', t, re.S)
    if m:
        t = m.group(1).strip()
    i, j = t.find('{'), t.rfind('}')
    if i < 0 or j <= i:
        return None
    try:
        return json.loads(t[i:j + 1])
    except ValueError:
        return None


# ---------- Read ----------

def strips(path, layout):
    """Frame -> JPEG strips at reading size: a single page in 3, each page of a spread in 2."""
    from PIL import Image
    im = Image.open(path).convert('RGB')
    w, h = im.size
    pages = [(0, w)] if layout == 'single' else [(0, w // 2 + w // 40), (w // 2 - w // 40, w)]
    n = 3 if layout == 'single' else 2
    out = []
    for x0, x1 in pages:
        step = h / n
        for i in range(n):
            y0, y1 = max(0, int(i * step - h * 0.04)), min(h, int((i + 1) * step + h * 0.04))
            part = im.crop((x0, y0, x1, y1))
            part.thumbnail((STRIP_MAX, STRIP_MAX))
            buf = io.BytesIO()
            part.save(buf, 'JPEG', quality=88)
            out.append(buf.getvalue())
    return out


def age_numbers(v):
    out = []
    for a in v if isinstance(v, list) else [v]:
        out += re.findall(r'\d+', str(a))
    return out


def score_read(item, answer):
    """-> dict(gold, name, strict, pat_gold, pat_ok). Each predicted person is used once."""
    pred = []
    for h in (answer or {}).get('households') or []:
        for p in (h or {}).get('persons') or []:
            if isinstance(p, dict) and p.get('given'):
                pred.append({'key': score.given_key(str(p['given']).replace('?', '')),
                             'ages': age_numbers(p.get('ages', [])), 'pat': str(p.get('patronymic') or ''),
                             'used': False})
    o = {'gold': len(item['gold']), 'name': 0, 'strict': 0, 'pat_gold': 0, 'pat_ok': 0}
    todo = []
    for g in item['gold']:  # first pass: name and age together
        key = score.given_key(g['given'])
        hit = next((p for p in pred if not p['used'] and p['key'] == key
                    and (not g['age'] or g['age'] in p['ages'])), None)
        if hit:
            hit['used'] = True
            o['name'] += 1
            o['strict'] += 1
            if g['patronymic']:
                o['pat_gold'] += 1
                o['pat_ok'] += bool(hit['pat']) and score.same_patronymic(g['patronymic'], hit['pat'].replace('?', ''))
        else:
            todo.append(key)
    for key in todo:  # second pass: the name alone
        hit = next((p for p in pred if not p['used'] and p['key'] == key), None)
        if hit:
            hit['used'] = True
            o['name'] += 1
    return o


def run_read(a, models, budget):
    items = json.load(open(os.path.join(ROOT, 'tracks', 'read', 'items.json'), encoding='utf-8'))['items']
    if a.limit:
        items = core_items(items) if a.limit == CORE_FRAMES else items[::max(1, len(items) // a.limit)][:a.limit]
    jobs = []
    for m in models:
        for it in items:
            out = os.path.join(OUT, 'read', m['name'], f"{it['volume']}_{it['frame']:04d}.json")
            old = json.load(open(out, encoding='utf-8')) if os.path.exists(out) else None
            if old is None or (not cut_off(old) and (old.get('error') or old.get('answer') is None)):
                jobs.append((m, it, out))

    def one(job):
        m, it, out = job
        worst = m.get('max_usd_read', 0.6)
        if not budget.take(worst):
            return 'budget'
        cost, rec = 0.0, {'volume': it['volume'], 'frame': it['frame'], 'system': m['name']}
        try:
            imgs = strips(os.path.join(a.volumes, it['volume'], f"{it['frame']:04d}.jpg"), it['layout'])
            sides = '; first the left page, then the right page' if it['layout'] == 'spread' else ''
            content = [('image', b) for b in imgs] + [('text', READ_PROMPT.format(
                sides=sides, year=it['year'], kind='revision' if it['kind'] == 'revision' else 'confession'))]
            t0 = time.time()
            text, cost, tokens = call(m, None, content, MAX_OUT['read'])
            rec.update(cost_usd=round(cost, 5), seconds=round(time.time() - t0, 1), tokens=tokens, max_out=MAX_OUT['read'],
                       answer=parse_json(text), raw=text if parse_json(text) is None else None)
        except Exception as e:
            rec['error'] = f'{e.__class__.__name__}: {str(e)[:200]}'
            cost = getattr(e, 'usd', 0.0)
            rec['cost_usd'] = round(cost, 5)
            rec['max_out'] = min(MAX_OUT['read'], m.get('max_out', MAX_OUT['read']))
        budget.give(worst, cost)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        json.dump(rec, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
        return rec.get('error') or 'ok'
    return jobs, one


# ---------- Link ----------

def corpus_text(place):
    d = json.load(open(os.path.join(ROOT, 'tracks', 'link', place + '.json'), encoding='utf-8'))
    lines = [f"Transcriptions of the households of one place. Line format: {d['line_format']}."]
    for v in d['volumes']:
        lines.append(f"\n===== volume {v['id']} ({v['year']}, {v['kind']} list)")
        for h in v['households']:
            lines.append(f"-- frame {h['frame']}, household {h['no']}")
            lines += h['lines']
    return '\n'.join(lines)


def run_link(a, models, budget):
    tasks = a.task or sorted(os.path.basename(os.path.dirname(p))
                             for p in glob.glob(os.path.join(ROOT, 'tasks', '*', 'task.json')))
    jobs = []
    for m in models:
        for n in range(1, a.runs + 1):
            for t in tasks:
                out = os.path.join(OUT, 'link', m['name'], t, f'run{n}.json')
                old = (json.load(open(out, encoding='utf-8')).get('run') or {}) if os.path.exists(out) else None
                if old is None or (not cut_off(old) and (old.get('error') or old.get('note'))):
                    jobs.append((m, t, out))
    cache = {}

    def one(job):
        m, t, out = job
        worst = m.get('max_usd_call', 2.5)
        if not budget.take(worst):
            return 'budget'
        task = json.load(open(os.path.join(ROOT, 'tasks', t, 'task.json'), encoding='utf-8'))
        place = re.sub(r'-\d+$', '', t)
        if place not in cache:
            cache[place] = corpus_text(place)
        ask = ('The person:\n' + json.dumps({k: task[k] for k in ('root', 'questionnaire')}, ensure_ascii=False, indent=1)
               + '\nFind the ancestors of this person in the transcriptions above. JSON only.')
        cost, res, err, t0 = 0.0, None, None, time.time()
        try:
            text, cost, tokens = call(m, LINK_SYSTEM, [('cached_text', cache[place]), ('text', ask)], MAX_OUT['link'])
            res = parse_json(text)
            if res is None or not isinstance(res.get('people'), dict):
                err, res = 'no JSON answer', {'people': {}}
        except Exception as e:
            err, res, tokens = f'{e.__class__.__name__}: {str(e)[:200]}', {'people': {}}, {}
            cost = getattr(e, 'usd', 0.0)
        budget.give(worst, cost)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        json.dump({'task': t, 'system': m['name'] + ' (link track)', 'cost_usd': round(cost, 5),
                   'minutes': round((time.time() - t0) / 60, 2), 'people': res.get('people', {}),
                   'missing_books': res.get('missing_books', []),
                   'run': {'tokens': tokens, 'error': err, 'note': err,
                           'max_out': min(MAX_OUT['link'], m.get('max_out', MAX_OUT['link']))}}, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        return err or 'ok'
    # the first task of each place goes first and alone, so the rest read the cache
    jobs.sort(key=lambda j: (j[0]['name'], re.sub(r'-\d+$', '', j[1])))
    return jobs, one


# ---------- scores ----------

CORE_FRAMES = 21


def core_items(items):
    """The frames every system is compared on: every fourth item, 21 frames over all volumes."""
    return items[::max(1, len(items) // CORE_FRAMES)][:CORE_FRAMES]


def read_scores(core=True):
    """Per system. core=True: only the common frames, so that systems are compared on the same
    pages; a system with fewer than CORE_FRAMES of them is incomplete."""
    every = json.load(open(os.path.join(ROOT, 'tracks', 'read', 'items.json'), encoding='utf-8'))['items']
    items = {(i['volume'], i['frame']): i for i in (core_items(every) if core else every)}
    out = {}
    for d in sorted(glob.glob(os.path.join(OUT, 'read', '*'))):
        tot = {'gold': 0, 'name': 0, 'strict': 0, 'pat_gold': 0, 'pat_ok': 0, 'frames': 0, 'usd': 0.0, 'cut_off': 0}
        for p in glob.glob(os.path.join(d, '*.json')):
            r = json.load(open(p, encoding='utf-8'))
            it = items.get((r['volume'], r['frame']))
            if it is None or (not cut_off(r) and (r.get('error') or r.get('answer') is None)):
                continue
            o = score_read(it, r.get('answer'))   # a cut-off answer is an empty answer
            tot['cut_off'] += cut_off(r)
            for k in o:
                tot[k] += o[k]
            tot['frames'] += 1
            tot['usd'] += r.get('cost_usd') or 0
        if tot['frames']:
            out[os.path.basename(d)] = tot
    return out


def link_scores():
    out = {}
    for d in sorted(glob.glob(os.path.join(OUT, 'link', '*'))):
        tot = {'slots': 0, 'points': 0.0, 'claimed': 0, 'wrong': 0, 'overclaim': 0, 'runs': 0, 'usd': 0.0, 'tasks': set(), 'cut_off': 0}
        for p in glob.glob(os.path.join(d, '*', 'run*.json')):
            r = json.load(open(p, encoding='utf-8'))
            if (r.get('run') or {}).get('error') and not cut_off(r.get('run') or {}):
                continue
            ref = json.load(open(os.path.join(ROOT, 'tasks', r['task'], 'reference.json'), encoding='utf-8'))
            o = score.score(ref, r)   # a cut-off answer has no people: every slot is missed
            tot['cut_off'] += cut_off(r.get('run') or {})
            tot['slots'] += o['slots']
            tot['points'] += o['points']
            tot['claimed'] += o['slots'] - o['missed']
            tot['wrong'] += o['false'] + o['false_guess']
            tot['overclaim'] += o['overclaim']
            tot['runs'] += 1
            tot['usd'] += r.get('cost_usd') or 0
            tot['tasks'].add(r['task'])
        if tot['runs']:
            tot['tasks'] = len(tot['tasks'])
            out[os.path.basename(d)] = tot
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('track', choices=('read', 'link', 'score'))
    ap.add_argument('models', nargs='?')
    ap.add_argument('--volumes')
    ap.add_argument('--max-total-usd', type=float)
    ap.add_argument('--runs', type=int, default=1)
    ap.add_argument('--task', action='append')
    ap.add_argument('--limit', type=int, help='read: use about N frames spread over the items')
    ap.add_argument('--threads', type=int, default=4)
    ap.add_argument('--keys-file')
    a = ap.parse_args(argv)
    if a.track == 'score':
        full = read_scores(core=False)
        for name, t in read_scores().items():
            t['usd'] = full[name]['usd']
            print(f"read  {name:<34} [{full[name]['frames']:>2} frames in all: {100 * full[name]['strict'] / full[name]['gold']:5.1f} %]  common {t['frames']:>2}/21: name+age {100 * t['strict'] / t['gold']:5.1f} %  name {100 * t['name'] / t['gold']:5.1f} %  "
                  f"patronymic {100 * t['pat_ok'] / max(1, t['pat_gold']):5.1f} %  frames {t['frames']}  "
                  f"gold {t['gold']}  cut off {t['cut_off']}  ${t['usd']:.2f}")
        for name, t in link_scores().items():
            print(f"link  {name:<34} score {100 * t['points'] / t['slots']:5.1f} %  wrong per 100 claims "
                  f"{100 * t['wrong'] / max(1, t['claimed']):4.1f}  runs {t['runs']}  tasks {t['tasks']}  cut off {t['cut_off']}  ${t['usd']:.2f}")
        return 0
    if not a.models or a.max_total_usd is None or (a.track == 'read' and not a.volumes):
        print('ERROR: models.json, --max-total-usd and (for read) --volumes are required')
        return 2
    if a.keys_file:
        sa.load_keys(a.keys_file)
    models = json.load(open(a.models, encoding='utf-8'))
    for m in models:
        sa.price_of(m['model'], m.get('price'))  # refuse to run a model without a price
    budget = Budget(a.max_total_usd)
    jobs, one = (run_read if a.track == 'read' else run_link)(a, models, budget)
    print(f'{len(jobs)} calls to do, limit ${a.max_total_usd:.2f}', flush=True)
    done = {}
    if a.track == 'link':  # warm the cache: the first job of every (model, place) alone
        seen, first, rest = set(), [], []
        for j in jobs:
            k = (j[0]['name'], re.sub(r'-\d+$', '', j[1]))
            (rest if k in seen else first).append(j)
            seen.add(k)
        with ThreadPoolExecutor(a.threads) as ex:
            for r in ex.map(one, first):
                done[r] = done.get(r, 0) + 1
        jobs = rest
    with ThreadPoolExecutor(a.threads) as ex:
        for i, r in enumerate(ex.map(one, jobs)):
            done[r] = done.get(r, 0) + 1
            if i % 20 == 19:
                print(f'  {i + 1} done, ${budget.spent:.2f}', flush=True)
    print(f'spent ${budget.spent:.2f}; outcomes: {done}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

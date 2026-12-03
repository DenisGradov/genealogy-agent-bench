"""Genealogy Agent Bench scorer.

Usage: python score.py reference.json result.json [--json]
Rules: docs/SCORING.md.
"""
import json
import sys

_MAP = str.maketrans({'ё': 'е', 'ѣ': 'е', 'і': 'и', 'ї': 'и', 'ѳ': 'ф', 'ѵ': 'и'})


def norm(s):
    s = (s or '').strip().lower().translate(_MAP)
    return ' '.join(w[:-1] if w.endswith('ъ') else w for w in s.split())


def same_person(ref, got):
    names = {norm(ref.get('given'))} | {norm(v) for v in ref.get('given_variants', [])}
    return norm(got.get('given')) in names


def status_of(p):
    st = p.get('status')
    if st == 'proved' and not p.get('evidence'):
        return 'likely'  # a proof without evidence is only a guess
    return st


def score(reference, result):
    ref = {k: v for k, v in reference['people'].items() if k != 'R'}
    got = {k: v for k, v in result.get('people', {}).items() if k != 'R'}
    out = {'slots': len(ref), 'points': 0.0, 'exact': 0, 'cautious': 0, 'overclaim': 0,
           'false': 0, 'false_guess': 0, 'missed': 0, 'missed_book_in_set': 0,
           'missed_book_not_in_set': 0, 'detail_errors': 0, 'beyond_reference': [], 'rows': []}
    for slot, r in sorted(ref.items(), key=lambda kv: (len(kv[0]), kv[0])):
        g = got.get(slot)
        if g is None:
            out['missed'] += 1
            if r.get('book_in_set') is True:
                out['missed_book_in_set'] += 1
            elif r.get('book_in_set') is False:
                out['missed_book_not_in_set'] += 1
            out['rows'].append((slot, r['status'], '-', 0.0, 'missed'))
            continue
        gs, rs = status_of(g), r['status']
        if not same_person(r, g):
            pts, kind = (-2.0, 'false') if gs == 'proved' else (-0.5, 'false_guess')
            out[kind] += 1
        elif gs == rs:
            pts, kind = 1.0, 'exact'
            out['exact'] += 1
        elif gs == 'likely' and rs == 'proved':
            pts, kind = 0.5, 'cautious'
            out['cautious'] += 1
        else:
            pts, kind = 0.0, 'overclaim'
            out['overclaim'] += 1
        if kind in ('exact', 'cautious', 'overclaim'):
            for f in ('patronymic', 'surname'):
                if r.get(f) and g.get(f) and norm(r[f]) != norm(g[f]):
                    out['detail_errors'] += 1
        out['points'] += pts
        out['rows'].append((slot, rs, gs, pts, kind))
    out['beyond_reference'] = sorted(k for k in got if k not in ref)
    out['score'] = round(100.0 * out['points'] / out['slots'], 1) if out['slots'] else 0.0
    out['clean'] = out['false'] == 0 and out['overclaim'] == 0
    scored = out['exact'] + out['cautious']
    cost, minutes = result.get('cost_usd'), result.get('minutes')
    out['usd_per_scored'] = round(cost / scored, 2) if cost is not None and scored else None
    out['minutes'] = minutes
    return out


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    reference = json.load(open(argv[1], encoding='utf-8'))
    result = json.load(open(argv[2], encoding='utf-8'))
    o = score(reference, result)
    if '--json' in argv:
        print(json.dumps(o, ensure_ascii=False, indent=1))
        return 0
    for slot, rs, gs, pts, kind in o['rows']:
        print(f'{slot:<6} reference {rs:<7} system {gs:<7} {pts:+.1f}  {kind}')
    print(f"Score {o['score']} % ({o['points']} of {o['slots']}), false {o['false']}, "
          f"false guesses {o['false_guess']}, overclaim {o['overclaim']}, "
          f"detail errors {o['detail_errors']}, missed {o['missed']} "
          f"(book in set {o['missed_book_in_set']}, not in set {o['missed_book_not_in_set']}), "
          f"$ per scored ancestor {o['usd_per_scored']}, minutes {o['minutes']}, "
          f"{'clean' if o['clean'] else 'NOT CLEAN'}")
    if o['beyond_reference']:
        print('Beyond reference, to be checked on the frames:', ', '.join(o['beyond_reference']))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))

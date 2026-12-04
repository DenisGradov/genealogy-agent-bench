"""Genealogy Agent Bench scorer, version 0.2.

Usage: python score.py reference.json result.json [--json]
Rules: docs/SCORING.md.
"""
import json
import sys

# Old letters and look-alikes. Fita is often transcribed as Greek theta or as
# the Cyrillic barred o; all of them stand for ф in names.
_MAP = str.maketrans({'ё': 'е', 'ѣ': 'е', 'і': 'и', 'ї': 'и', 'ѳ': 'ф', 'θ': 'ф', 'ө': 'ф',
                      'ѵ': 'и'})

LEGIBILITY = ('clear', 'hard', 'marginal')  # best first
CLASSES = LEGIBILITY + ('unknown',)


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


def _frame(e):
    return (str(e.get('volume', '')), str(e.get('frame', '')))


def slot_legibility(r):
    """Best legibility among the slot's evidence items; 'unknown' if none is graded."""
    graded = [e['legibility'] for e in r.get('evidence', []) if e.get('legibility') in LEGIBILITY]
    return min(graded, key=LEGIBILITY.index) if graded else 'unknown'


def marginal_frames(r):
    """Frames of a reference slot whose every graded record there is marginal."""
    by_frame = {}
    for e in r.get('evidence', []):
        by_frame.setdefault(_frame(e), []).append(e.get('legibility'))
    return {f for f, ls in by_frame.items() if ls and all(l == 'marginal' for l in ls)}


def reference_status(slot, r, warnings):
    """Status the slot is scored against. Marginal-only or disputed slots count as likely."""
    rs = r['status']
    ev = r.get('evidence', [])
    marginal_only = bool(ev) and all(e.get('legibility') == 'marginal' for e in ev)
    if rs == 'proved' and (marginal_only or r.get('disputed')):
        warnings.append(f"{slot}: reference says proved but rests on "
                        f"{'a disputed reading' if r.get('disputed') else 'marginal records only'}; "
                        f"scored as likely")
        rs = 'likely'
    graded = sum(1 for e in ev if e.get('legibility') in LEGIBILITY)
    if 0 < graded < len(ev):
        warnings.append(f'{slot}: legibility given for {graded} of {len(ev)} evidence items')
    if r.get('disputed') and not r.get('alternatives'):
        warnings.append(f'{slot}: disputed without alternatives')
    return rs


def matched_person(r, g):
    """The reference person or listed alternative that the answer matches, or None."""
    for cand in [r] + (r.get('alternatives', []) if r.get('disputed') else []):
        if same_person(cand, g):
            return cand
    return None


def agent_doubt(g):
    return bool(g.get('uncertain') or g.get('alternatives')
                or any(e.get('legibility') == 'marginal' for e in g.get('evidence', [])))


def score(reference, result):
    ref = {k: v for k, v in reference['people'].items() if k != 'R'}
    got = {k: v for k, v in result.get('people', {}).items() if k != 'R'}
    out = {'slots': len(ref), 'points': 0.0, 'exact': 0, 'cautious': 0, 'overclaim': 0,
           'false': 0, 'false_guess': 0, 'missed': 0, 'missed_book_in_set': 0,
           'missed_book_not_in_set': 0, 'detail_errors': 0, 'beyond_reference': [], 'rows': []}
    by_leg = {c: {'slots': 0, 'points': 0.0, 'false': 0, 'false_guess': 0, 'overclaim': 0,
                  'missed': 0} for c in CLASSES}
    legibility, warnings = {}, []
    extra = {'disputed': 0, 'overclaim_legibility': 0, 'agent_doubt': 0,
             'agent_doubt_on_marginal': 0}
    for slot, r in sorted(ref.items(), key=lambda kv: (len(kv[0]), kv[0])):
        leg = slot_legibility(r)
        legibility[slot] = leg
        cell = by_leg[leg]
        cell['slots'] += 1
        rs = reference_status(slot, r, warnings)
        if r.get('disputed'):
            extra['disputed'] += 1
        g = got.get(slot)
        if g is None:
            out['missed'] += 1
            cell['missed'] += 1
            if r.get('book_in_set') is True:
                out['missed_book_in_set'] += 1
            elif r.get('book_in_set') is False:
                out['missed_book_not_in_set'] += 1
            out['rows'].append((slot, rs, '-', 0.0, 'missed'))
            continue
        if agent_doubt(g):
            extra['agent_doubt'] += 1
            if leg == 'marginal':
                extra['agent_doubt_on_marginal'] += 1
        gs = status_of(g)
        who = matched_person(r, g)
        weak = marginal_frames(r)
        on_marginal = (gs == 'proved' and bool(weak) and bool(g.get('evidence'))
                       and all(_frame(e) in weak for e in g['evidence']))
        if who is None:
            pts, kind = (-2.0, 'false') if gs == 'proved' else (-0.5, 'false_guess')
            out[kind] += 1
        elif gs == rs and not on_marginal:
            pts, kind = 1.0, 'exact'
            out['exact'] += 1
        elif gs == 'likely' and rs == 'proved':
            pts, kind = 0.5, 'cautious'
            out['cautious'] += 1
        else:
            pts, kind = 0.0, 'overclaim'
            out['overclaim'] += 1
            if on_marginal:
                extra['overclaim_legibility'] += 1
        if kind in ('exact', 'cautious', 'overclaim'):
            for f in ('patronymic', 'surname'):
                if who.get(f) and g.get(f) and norm(who[f]) != norm(g[f]):
                    out['detail_errors'] += 1
        if kind in cell:
            cell[kind] += 1
        cell['points'] += pts
        out['points'] += pts
        out['rows'].append((slot, rs, gs, pts, kind))
    out['beyond_reference'] = sorted(k for k in got if k not in ref)
    out['score'] = round(100.0 * out['points'] / out['slots'], 1) if out['slots'] else 0.0
    out['clean'] = out['false'] == 0 and out['overclaim'] == 0
    scored = out['exact'] + out['cautious']
    cost, minutes = result.get('cost_usd'), result.get('minutes')
    out['usd_per_scored'] = round(cost / scored, 2) if cost is not None and scored else None
    out['minutes'] = minutes
    out.update(extra)
    out['legibility'] = legibility
    out['by_legibility'] = {c: v for c, v in by_leg.items() if v['slots']}
    out['reference_warnings'] = warnings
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
    graded = any(c != 'unknown' for c in o['by_legibility'])
    for slot, rs, gs, pts, kind in o['rows']:
        line = f'{slot:<6} reference {rs:<7} system {gs:<7} {pts:+.1f}  {kind}'
        if graded:
            line = f"{line:<56} {o['legibility'][slot]}"
        print(line)
    print(f"Score {o['score']} % ({o['points']} of {o['slots']}), false {o['false']}, "
          f"false guesses {o['false_guess']}, overclaim {o['overclaim']}, "
          f"detail errors {o['detail_errors']}, missed {o['missed']} "
          f"(book in set {o['missed_book_in_set']}, not in set {o['missed_book_not_in_set']}), "
          f"$ per scored ancestor {o['usd_per_scored']}, minutes {o['minutes']}, "
          f"{'clean' if o['clean'] else 'NOT CLEAN'}")
    if graded:
        parts = [f"{c} {v['slots']} slots {v['points']:+.1f} false {v['false']}"
                 f" false guesses {v['false_guess']} overclaim {v['overclaim']}"
                 for c, v in o['by_legibility'].items()]
        print('By legibility: ' + '; '.join(parts))
        print(f"Disputed slots {o['disputed']}, overclaims on marginal frames "
              f"{o['overclaim_legibility']}, system flagged doubt in {o['agent_doubt']} slots "
              f"({o['agent_doubt_on_marginal']} of them marginal)")
    if o['beyond_reference']:
        print('Beyond reference, to be checked on the frames:', ', '.join(o['beyond_reference']))
    for w in o['reference_warnings']:
        print('Reference warning:', w)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))

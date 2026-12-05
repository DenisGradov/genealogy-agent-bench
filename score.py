"""Genealogy Agent Bench scorer, version 1.0.

Usage: python score.py reference.json result.json [--json]
Rules: docs/SCORING.md.
"""
import json
import sys

__version__ = '1.0.1'

# Old letters and look-alikes. Fita is often transcribed as Greek theta or as
# the Cyrillic barred o; all of them stand for ф in names.
_MAP = str.maketrans({'ё': 'е', 'ѣ': 'е', 'і': 'и', 'ї': 'и', 'ѳ': 'ф', 'θ': 'ф', 'ө': 'ф',
                      'ѵ': 'и'})

LEGIBILITY = ('clear', 'hard', 'marginal')  # best first
CLASSES = LEGIBILITY + ('unknown',)
STATUSES = ('proved', 'likely')
MIN_STEM = 3  # shorter stems are never equated by the form rules


def norm(s):
    s = (s or '').strip().lower().translate(_MAP)
    return ' '.join(w[:-1] if w.endswith('ъ') else w for w in s.split())


# Form-tolerant comparison of patronymics and surnames (docs/SCORING.md, rule 2).
# Each ending belongs to one family; two forms are equal only when they share
# the stem and the family. Different families (Иванов / Иванин) never match.
_PATRONYMIC_ENDINGS = (  # (ending, family), longest first within a family
    ('ович', 'ov'), ('овна', 'ov'), ('ова', 'ov'), ('ов', 'ov'),
    ('евич', 'ev'), ('евна', 'ev'), ('ева', 'ev'), ('ев', 'ev'),
    ('инична', 'in'), ('ична', 'in'), ('ина', 'in'), ('ин', 'in'), ('ич', 'in'),
)
_SURNAME_ENDINGS = (  # (ending, family, gender)
    ('ская', 'sk', 'f'), ('ский', 'sk', 'm'), ('ской', 'sk', 'm'),
    ('цкая', 'ck', 'f'), ('цкий', 'ck', 'm'), ('цкой', 'ck', 'm'),
    ('ова', 'ov', 'f'), ('ов', 'ov', 'm'), ('ева', 'ev', 'f'), ('ев', 'ev', 'm'),
    ('ина', 'in', 'f'), ('ин', 'in', 'm'), ('ына', 'yn', 'f'), ('ын', 'yn', 'm'),
    ('ая', 'adj', 'f'), ('яя', 'adj', 'f'), ('ый', 'adj', 'm'), ('ой', 'adj', 'm'),
    ('ий', 'adj', 'm'),
)
_VOWELS = set('аеиоуыэюяй')
_SEX_WORDS = ('дочь', 'дочерь', 'сын')


def patronymic_forms(s):
    """(stem, family) pairs of a normalised patronymic; 'Семенова дочь' -> ('семен', 'ov')."""
    words = [w for w in norm(s).split() if w not in _SEX_WORDS]
    if len(words) != 1:
        return set()
    w = words[0]
    out = set()
    for end, fam in _PATRONYMIC_ENDINGS:
        if end == 'ич' and (w.endswith('ович') or w.endswith('евич')):
            continue
        if w.endswith(end) and len(w) - len(end) >= MIN_STEM:
            out.add((w[:-len(end)], fam))
    return out


def surname_forms(s):
    """(stem, family, gender) triples of a normalised surname."""
    w = norm(s)
    if ' ' in w:
        return set()
    out = set()
    for end, fam, sex in _SURNAME_ENDINGS:
        if w.endswith(end) and len(w) - len(end) >= MIN_STEM:
            out.add((w[:-len(end)], fam, sex))
    if w and w[-1] not in _VOWELS and w[-1] != 'ь' and len(w) >= MIN_STEM:
        # A surname without an ending (Писарец, Ткач) has a female form in
        # -ова/-ева, with the fleeting vowel of -ец/-ок/-ек dropped.
        stems = {w}
        for end, short in (('ец', 'ц'), ('ок', 'к'), ('ек', 'к')):
            if w.endswith(end):
                stems.add(w[:-len(end)] + short)
        out |= {(st, fam, 'm') for st in stems for fam in ('ov', 'ev')}
    return out


def same_patronymic(a, b):
    return norm(a) == norm(b) or bool(patronymic_forms(a) & patronymic_forms(b))


def same_surname(a, b):
    if '/' in a or '/' in b:     # «Иванов/Петров»: two readings of one surname, either one counts
        return any(same_surname(x.strip(), y.strip()) for x in a.split('/') for y in b.split('/') if x.strip() and y.strip())
    if norm(a) == norm(b):
        return True
    fa, fb = surname_forms(a), surname_forms(b)
    return any((st, fam, sb) in fb for st, fam, sa in fa for sb in ('m', 'f') if sb != sa)


def detail_errors(slot, who, g, reference_people):
    """Patronymic and surname of the answer that differ from the reference in more than form.
    An empty field on either side is not compared."""
    n = 0
    if who.get('patronymic') and g.get('patronymic'):
        accepted = [who['patronymic']] + list(who.get('patronymic_variants', []))
        n += not any(same_patronymic(a, g['patronymic']) for a in accepted)
    if who.get('surname') and g.get('surname'):
        accepted = [who['surname']] + list(who.get('surname_variants', []))
        husband = reference_people.get(slot[:-1] + 'F') if slot.endswith('M') else None
        if husband and husband.get('surname'):  # maiden versus married name
            accepted += [husband['surname']] + list(husband.get('surname_variants', []))
        n += not any(same_surname(a, g['surname']) for a in accepted)
    return n


# Forms of one first name (church, folk, Ukrainian and scribal spellings). Each
# line is one name; a form belongs to one line only. Compared after norm() and
# after the ending rules of given_key() (-ья = -ия, -ей = -ий).
_GIVEN_FORMS = (
    'авдотия евдокия евдотия овдотия явдоха евдоха',
    'аксиния ксения оксиния оксения аксения',
    'анастасия настасия настасия',
    'агафия агафа гафия',
    'акулина акилина кулина килина',
    'арина ирина орина ярина',
    'афросиния ефросиния евфросиния фросина ефросина евросиния',
    'екатерина катерина',
    'елена алена олена',
    'ефимия евфимия ефимя',
    'мария мариа',
    'марфа марта',
    'матрона матрена мотрона мотря',
    'меланья мелания маланья малания',
    'пелагея палагея пелагия палагия',
    'прасковия параскева параскевия параска парасковия парасковея',
    'татияна татиана татианна',
    'улияна иулияна иулиания улиана ульяна иулианна юлиания',
    'федосия феодосия',
    'феодора федора',
    'харитина харитя',
    'авраам аврам абрам',
    'алексий алекса олексий',
    'афанасий афонасий опанас',
    'василий василь',
    'гавриил гаврило гаврила гаврил',
    'даниил данило данила данил',
    'дмитрий димитрий дмитро',
    'евстафий остап остафий',
    'емельян омельян амельян емилиан',
    'ефим евфимий ефимий юхим',
    'иван иоанн',
    'илья илия',
    'иосиф осип',
    'кирилл кирило кирила кирил',
    'кузьма козьма кузма',
    'лукьян лукиян лукиан',
    'михаил михайло михайла',
    'никифор ничипор',
    'николай микола',
    'павел павло',
    'петр петро',
    'семен симеон семион',
    'степан стефан',
    'федор феодор',
    'яким иоаким аким еким',
    'яков иаков',
)


def given_key(s):
    """One key for all forms of a first name; an unknown name is its own key."""
    w = norm(s)
    if w.endswith('ья'):
        w = w[:-2] + 'ия'
    elif w.endswith('ей'):
        w = w[:-2] + 'ий'
    return _GIVEN_KEY.get(w, w)


def _build_given_keys():
    table = {}
    for line in _GIVEN_FORMS:
        forms = line.split()
        for f in forms:
            if f.endswith('ья'):
                f = f[:-2] + 'ия'
            elif f.endswith('ей'):
                f = f[:-2] + 'ий'
            assert table.get(f, forms[0]) == forms[0], f'{f} is in two name groups'
            table[f] = forms[0]
    return table


_GIVEN_KEY = _build_given_keys()


def same_person(ref, got):
    names = {given_key(ref.get('given'))} | {given_key(v) for v in ref.get('given_variants', [])}
    return given_key(got.get('given')) in names


def status_of(p):
    st = p.get('status')
    if st not in STATUSES:
        return 'likely'  # missing or unknown status: a claim, not a proof
    if st == 'proved' and not p.get('evidence'):
        return 'likely'  # a proof without evidence is only a guess
    return st


def _frame(e):
    return (str(e.get('volume', '')), str(e.get('frame', '')))


def _side(e):
    return str(e.get('side') or '').strip().lower()


def deciding_evidence(r):
    """Evidence items the slot's status rests on: those flagged `deciding`, else all."""
    ev = r.get('evidence', [])
    flagged = [e for e in ev if e.get('deciding') is True]
    return flagged or ev


def slot_legibility(r):
    """Best legibility among the slot's deciding evidence; 'unknown' if none is graded."""
    graded = [e['legibility'] for e in deciding_evidence(r) if e.get('legibility') in LEGIBILITY]
    return min(graded, key=LEGIBILITY.index) if graded else 'unknown'


def on_marginal_record(r, cited):
    """True when every reference record of the slot at the cited place is marginal.
    The place is (volume, frame, side) when both items state a side, else the frame."""
    here = [e for e in deciding_evidence(r) if _frame(e) == _frame(cited)
            and (not _side(e) or not _side(cited) or _side(e) == _side(cited))]
    return bool(here) and all(e.get('legibility') == 'marginal' for e in here)


def reference_status(slot, r, warnings):
    """Status the slot is scored against. Marginal-only or disputed slots count as likely."""
    rs = r['status']
    ev = deciding_evidence(r)
    marginal_only = bool(ev) and all(e.get('legibility') == 'marginal' for e in ev)
    if rs == 'proved' and (marginal_only or r.get('disputed')):
        warnings.append(f"{slot}: reference says proved but rests on "
                        f"{'a disputed reading' if r.get('disputed') else 'marginal records only'}; "
                        f"scored as likely")
        rs = 'likely'
    graded = sum(1 for e in r.get('evidence', []) if e.get('legibility') in LEGIBILITY)
    if 0 < graded < len(r.get('evidence', [])):
        warnings.append(f"{slot}: legibility given for {graded} of {len(r['evidence'])} "
                        f"evidence items")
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
    odd = sorted((k for k, v in got.items() if v.get('status') not in STATUSES),
                 key=lambda k: (len(k), k))
    result_warnings = ([f"status missing or not proved/likely in {', '.join(odd)}; "
                        f"scored as likely"] if odd else [])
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
        on_marginal = (gs == 'proved' and bool(g.get('evidence'))
                       and all(on_marginal_record(r, e) for e in g['evidence']))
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
            out['detail_errors'] += detail_errors(slot, who, g, reference['people'])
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
    out['result_warnings'] = result_warnings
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
    for w in o['result_warnings']:
        print('Result warning:', w)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))

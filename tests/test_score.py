import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from score import score, norm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(n): return json.load(open(os.path.join(ROOT, 'examples', n), encoding='utf-8'))

def test_example():
    o = score(load('reference.json'), load('result.json'))
    assert o['slots'] == 10
    assert (o['exact'], o['cautious'], o['overclaim'], o['false'], o['false_guess']) == (4, 2, 1, 0, 1)
    assert o['points'] == 4 + 1 - 0.5 and o['score'] == 45.0
    assert o['missed'] == 2 and o['missed_book_in_set'] == 1 and o['missed_book_not_in_set'] == 1
    assert o['detail_errors'] == 1 and not o['clean'] and o['beyond_reference'] == ['FFM']

def test_false_proved_costs_two():
    ref = {'people': {'F': {'given': 'Иван', 'status': 'proved'}}}
    res = {'people': {'F': {'given': 'Петр', 'status': 'proved', 'evidence': [{}]}}}
    o = score(ref, res)
    assert o['points'] == -2 and o['false'] == 1 and not o['clean']

def test_proof_without_evidence_is_likely():
    ref = {'people': {'F': {'given': 'Иван', 'status': 'proved'}}}
    o = score(ref, {'people': {'F': {'given': 'Иванъ', 'status': 'proved'}}})
    assert o['points'] == 0.5 and o['cautious'] == 1

def test_norm():
    assert norm('Ѳеодосія') == norm('феодосия') and norm('Титъ') == 'тит'

# Version 0.2: legibility of the deciding record.

def ev(frame, leg=None, vol='V'):
    e = {'volume': vol, 'frame': frame, 'quote': 'invented'}
    if leg:
        e['legibility'] = leg
    return e

def test_example_by_legibility():
    o = score(load('reference.json'), load('result.json'))
    b = o['by_legibility']
    assert {c: v['slots'] for c, v in b.items()} == {'clear': 6, 'hard': 2, 'marginal': 1, 'unknown': 1}
    assert b['clear']['points'] == 4.5 and b['hard']['false_guess'] == 1 and b['marginal']['overclaim'] == 1
    assert o['legibility']['FFF'] == 'marginal' and o['disputed'] == 1
    assert o['overclaim_legibility'] == 1 and o['agent_doubt'] == 1 and o['reference_warnings'] == []

def test_old_reference_has_no_legibility():
    ref = {'people': {'F': {'given': 'Иван', 'status': 'proved', 'evidence': [ev(1)]}}}
    res = {'people': {'F': {'given': 'Иван', 'status': 'proved', 'evidence': [ev(1)]}}}
    o = score(ref, res)
    assert o['points'] == 1 and o['by_legibility'] == {'unknown': {
        'slots': 1, 'points': 1.0, 'false': 0, 'false_guess': 0, 'overclaim': 0, 'missed': 0}}
    assert o['overclaim_legibility'] == 0 and o['reference_warnings'] == []

def disputed_ref():
    return {'people': {'F': {'given': 'Михаил', 'status': 'likely', 'disputed': True,
                             'alternatives': [{'given': 'Мина', 'given_variants': ['Минай']}],
                             'evidence': [ev(5, 'marginal')]}}}

def test_disputed_alternative_counts_as_likely():
    o = score(disputed_ref(), {'people': {'F': {'given': 'Минай', 'status': 'likely', 'evidence': [ev(5)]}}})
    assert o['points'] == 1 and o['exact'] == 1

def test_disputed_proved_is_overclaim_not_false():
    o = score(disputed_ref(), {'people': {'F': {'given': 'Мина', 'status': 'proved', 'evidence': [ev(5)]}}})
    assert o['points'] == 0 and o['overclaim'] == 1 and o['false'] == 0
    assert o['overclaim_legibility'] == 1

def test_disputed_other_name_is_false():
    o = score(disputed_ref(), {'people': {'F': {'given': 'Петр', 'status': 'proved', 'evidence': [ev(5)]}}})
    assert o['points'] == -2 and o['false'] == 1
    assert o['by_legibility']['marginal']['false'] == 1

def test_alternatives_ignored_unless_disputed():
    ref = disputed_ref()
    ref['people']['F']['disputed'] = False
    o = score(ref, {'people': {'F': {'given': 'Мина', 'status': 'likely', 'evidence': [ev(5)]}}})
    assert o['false_guess'] == 1

def test_marginal_only_proved_reference_is_likely():
    ref = {'people': {'F': {'given': 'Иван', 'status': 'proved', 'evidence': [ev(5, 'marginal')]}}}
    o = score(ref, {'people': {'F': {'given': 'Иван', 'status': 'likely', 'evidence': [ev(5)]}}})
    assert o['points'] == 1 and o['exact'] == 1 and o['rows'][0][1] == 'likely'
    assert len(o['reference_warnings']) == 1

def test_proved_on_marginal_frame_only_is_overclaim():
    ref = {'people': {'F': {'given': 'Иван', 'status': 'proved',
                            'evidence': [ev(10, 'clear'), ev(11, 'marginal')]}}}
    weak = {'people': {'F': {'given': 'Иван', 'status': 'proved', 'evidence': [ev(11)]}}}
    good = {'people': {'F': {'given': 'Иван', 'status': 'proved', 'evidence': [ev(11), ev(10)]}}}
    o = score(ref, weak)
    assert o['legibility']['F'] == 'clear'
    assert o['points'] == 0 and o['overclaim'] == 1 and o['overclaim_legibility'] == 1 and not o['clean']
    assert score(ref, good)['exact'] == 1
    likely = {'people': {'F': {'given': 'Иван', 'status': 'likely', 'evidence': [ev(11)]}}}
    assert score(ref, likely)['cautious'] == 1

def test_hard_record_can_prove():
    ref = {'people': {'F': {'given': 'Иван', 'status': 'proved', 'evidence': [ev(3, 'hard')]}}}
    o = score(ref, {'people': {'F': {'given': 'Иван', 'status': 'proved', 'evidence': [ev(3)]}}})
    assert o['exact'] == 1 and o['by_legibility']['hard']['points'] == 1

def test_agent_doubt_is_counted_not_scored():
    ref = {'people': {'F': {'given': 'Иван', 'status': 'likely', 'evidence': [ev(3, 'marginal')]}}}
    res = {'people': {'F': {'given': 'Иван', 'status': 'likely', 'uncertain': True,
                            'alternatives': [{'given': 'Иона'}], 'evidence': [ev(3, 'marginal')]}}}
    o = score(ref, res)
    assert o['points'] == 1 and o['agent_doubt'] == 1 and o['agent_doubt_on_marginal'] == 1

def test_norm_fita_lookalikes():
    for s in ('Θеодор', 'θеодор', 'Ѳеодор', 'ѳеодор', 'Өеодор', 'өеодор'):
        assert norm(s) == 'феодор', s

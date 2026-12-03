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

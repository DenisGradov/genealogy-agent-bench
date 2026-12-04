import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from score import score, norm, same_person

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

# Version 0.2.1: unknown status, form-tolerant details, page sides, deciding records.

from score import same_patronymic, same_surname

def test_unknown_status_matching_is_likely_with_warning():
    ref = {'people': {'F': {'given': 'Иван', 'status': 'proved'},
                      'M': {'given': 'Анна', 'status': 'likely'}}}
    res = {'people': {'F': {'given': 'Иван', 'status': 'probable', 'evidence': [ev(1)]},
                      'M': {'given': 'Анна'}}}
    o = score(ref, res)
    assert (o['cautious'], o['exact'], o['overclaim']) == (1, 1, 0) and o['points'] == 1.5
    assert o['clean'] and o['result_warnings'] == [
        'status missing or not proved/likely in F, M; scored as likely']

def test_unknown_status_not_matching_is_false_guess():
    ref = {'people': {'F': {'given': 'Иван', 'status': 'proved'}}}
    o = score(ref, {'people': {'F': {'given': 'Петр', 'status': 'PROVED', 'evidence': [ev(1)]}}})
    assert o['false_guess'] == 1 and o['false'] == 0 and o['points'] == -0.5
    assert len(o['result_warnings']) == 1 and ' F;' in o['result_warnings'][0]

def test_known_status_has_no_result_warning():
    o = score(load('reference.json'), load('result.json'))
    assert o['result_warnings'] == []

def test_patronymic_forms_equal():
    for a, b in [('Семенов', 'Семенович'), ('Семенов', 'Семеновъ'), ('Семенов', 'Семенова дочь'),
                 ('Семенов', 'Семеновна'), ('Семенова', 'Семенов сын'), ('Андреев', 'Андреевич'),
                 ('Андреева', 'Андреевна'), ('Ильин', 'Ильич'), ('Ильин', 'Ильинична'),
                 ('Никитин', 'Никитична'), ('Кузьмин', 'Кузьмич'), ('Федоровъ', 'Ѳедоровна')]:
        assert same_patronymic(a, b), (a, b)

def test_patronymic_forms_not_equal():
    for a, b in [('Семенов', 'Семенихин'), ('Иванов', 'Иванин'), ('Андреев', 'Андрианович'),
                 ('Федоров', 'Федотович'), ('Петров', 'Петровский'), ('Ильин', 'Ильясович'),
                 ('Минин', 'Минаевич'), ('Семенов', 'Симеонович')]:
        assert not same_patronymic(a, b), (a, b)

def test_surname_forms_equal():
    for a, b in [('Иванов', 'Иванова'), ('Андреев', 'Андреева'), ('Ильин', 'Ильина'),
                 ('Писарец', 'Писарцова'), ('Ткач', 'Ткачева'), ('Пробный', 'Пробная'),
                 ('Вольский', 'Вольская'), ('Белой', 'Белая'), ('Образцовъ', 'Образцова')]:
        assert same_surname(a, b), (a, b)

def test_surname_forms_not_equal():
    for a, b in [('Иванов', 'Иванин'), ('Иванов', 'Иванина'), ('Образцов', 'Образцев'),
                 ('Писарец', 'Писарцев'), ('Примеров', 'Примерцев'), ('Петров', 'Петровская'),
                 ('Ткач', 'Ткачук'), ('Пробный', 'Пробной'), ('Иванова', 'Иванина')]:
        assert not same_surname(a, b), (a, b)

def details(ref_people, got):
    return score({'people': ref_people}, {'people': got})['detail_errors']

def test_detail_forms_are_not_errors():
    ref = {'F': {'given': 'Иван', 'patronymic': 'Семенов', 'surname': 'Писарец', 'status': 'likely'},
           'M': {'given': 'Анна', 'patronymic': 'Ильина', 'surname': 'Примерова', 'status': 'likely'}}
    got = {'F': {'given': 'Иван', 'patronymic': 'Семенович', 'surname': 'Писарец', 'status': 'likely'},
           'M': {'given': 'Анна', 'patronymic': 'Ильинична', 'surname': 'Писарцова', 'status': 'likely'}}
    assert details(ref, got) == 0  # mother: married surname of her husband
    got['M']['surname'] = 'Примерцева'
    assert details(ref, got) == 1
    got['F']['patronymic'] = 'Симеонович'
    assert details(ref, got) == 2

def test_married_surname_only_for_wife_of_the_slot():
    ref = {'F': {'given': 'Иван', 'surname': 'Писарец', 'status': 'likely'},
           'FF': {'given': 'Петр', 'surname': 'Образцов', 'status': 'likely'},
           'MF': {'given': 'Тит', 'surname': 'Пробный', 'status': 'likely'}}
    # FF is a man: the surname of another man is a detail error.
    assert details(ref, {'FF': {'given': 'Петр', 'surname': 'Писарец', 'status': 'likely'}}) == 1
    # The surname of the mother's father is not the father's surname.
    assert details(ref, {'MF': {'given': 'Тит', 'surname': 'Писарец', 'status': 'likely'}}) == 1

def test_detail_variants():
    ref = {'F': {'given': 'Иван', 'patronymic': 'Семенов', 'patronymic_variants': ['Симеонов'],
                 'surname': 'Писарец', 'surname_variants': ['Писсарец'], 'status': 'likely'}}
    got = {'F': {'given': 'Иван', 'patronymic': 'Симеонович', 'surname': 'Писсарец', 'status': 'likely'}}
    assert details(ref, got) == 0

def test_empty_detail_is_not_an_error():
    ref = {'F': {'given': 'Иван', 'patronymic': 'Семенов', 'surname': '', 'status': 'likely'}}
    got = {'F': {'given': 'Иван', 'patronymic': '', 'surname': 'Писарец', 'status': 'likely'}}
    assert details(ref, got) == 0

def sided(frame, side, leg=None, deciding=None):
    e = ev(frame, leg)
    if side:
        e['side'] = side
    if deciding is not None:
        e['deciding'] = deciding
    return e

def spread_ref():
    return {'people': {'F': {'given': 'Иван', 'status': 'proved',
                             'evidence': [sided(20, 'left', 'marginal'), sided(20, 'right', 'clear')]}}}

def test_spread_left_marginal_right_clear():
    proved = lambda *e: {'people': {'F': {'given': 'Иван', 'status': 'proved', 'evidence': list(e)}}}
    o = score(spread_ref(), proved(sided(20, 'left')))
    assert o['overclaim'] == 1 and o['overclaim_legibility'] == 1
    assert score(spread_ref(), proved(sided(20, 'Right')))['exact'] == 1
    # No side in the answer: frame level, and the frame has a clear record.
    assert score(spread_ref(), proved(ev(20)))['exact'] == 1
    # No sides in the reference: frame level, as in 0.2.
    ref = spread_ref()
    for e in ref['people']['F']['evidence']:
        del e['side']
    assert score(ref, proved(sided(20, 'left')))['exact'] == 1

def test_spread_side_against_marginal_only_frame():
    ref = {'people': {'F': {'given': 'Иван', 'status': 'proved',
                            'evidence': [ev(19, 'clear'), sided(20, 'left', 'marginal')]}}}
    res = {'people': {'F': {'given': 'Иван', 'status': 'proved', 'evidence': [sided(20, 'right')]}}}
    # The reference grades only the left page; the right page is like a frame the
    # reference does not list, so rule 10 does not apply (0.2 counted an overclaim).
    assert score(ref, res)['exact'] == 1
    res['people']['F']['evidence'] = [ev(20)]
    assert score(ref, res)['overclaim'] == 1

def deciding_ref(flag):
    d = None if flag is None else True
    n = None if flag is None else False
    return {'people': {'F': {'given': 'Иван', 'status': 'proved',
                             'evidence': [sided(30, '', 'clear', n), sided(31, '', 'marginal', d)]}}}

def test_deciding_record_sets_legibility():
    res = {'people': {'F': {'given': 'Иван', 'status': 'likely', 'evidence': [ev(31)]}}}
    old = score(deciding_ref(None), res)
    assert old['legibility']['F'] == 'clear' and old['cautious'] == 1
    new = score(deciding_ref(True), res)
    assert new['legibility']['F'] == 'marginal' and new['exact'] == 1
    assert new['rows'][0][1] == 'likely' and len(new['reference_warnings']) == 1

def test_deciding_marginal_same_frame_as_clear_mention():
    ref = {'people': {'F': {'given': 'Иван', 'status': 'proved',
                            'evidence': [sided(40, '', 'clear', False), sided(40, '', 'marginal', True),
                                         sided(41, '', 'clear', True)]}}}
    res = {'people': {'F': {'given': 'Иван', 'status': 'proved', 'evidence': [ev(40)]}}}
    o = score(ref, res)
    assert o['legibility']['F'] == 'clear' and o['overclaim_legibility'] == 1
    ref['people']['F']['evidence'][0]['deciding'] = True
    assert score(ref, res)['exact'] == 1

def test_example_without_deciding_flags_shows_the_old_problem():
    ref = load('reference.json')
    for v in ref['people'].values():
        for e in v['evidence']:
            e.pop('deciding', None)
    o = score(ref, load('result.json'))
    assert o['legibility']['FFF'] == 'clear' and o['overclaim_legibility'] == 0
    assert o['score'] == 45.0  # FFF is disputed, so the points do not change


def test_forms_of_one_first_name_are_one_person():
    for a, b in [('Авдотья', 'Евдотья'), ('Авдотья', 'Евдокія'), ('Яким', 'Іоакимъ'), ('Степан', 'Стефанъ'),
                 ('Василий', 'Василей'), ('Григорий', 'Григорей'), ('Пелагея', 'Палагея'),
                 ('Афросинья', 'Евфросинія'), ('Осип', 'Иосиф'), ('Данило', 'Даниилъ'), ('Иван', 'Іоаннъ'),
                 ('Агафья', 'Агафія'), ('Остап', 'Евстафий'), ('Прасковья', 'Параскева')]:
        assert same_person({'given': a}, {'given': b}), (a, b)
        assert same_person({'given': b}, {'given': a}), (b, a)


def test_different_first_names_stay_different():
    for a, b in [('Яков', 'Яким'), ('Иван', 'Илья'), ('Марья', 'Марфа'), ('Федор', 'Федот'),
                 ('Анна', 'Агафья'), ('Демьян', 'Данило'), ('Ефим', 'Яким'), ('Алексей', 'Александр'),
                 ('Евдокия', 'Евфимия'), ('Исай', 'Исаак'), ('Матвей', 'Мартын'), ('Ксения', 'Устинья')]:
        assert not same_person({'given': a}, {'given': b}), (a, b)

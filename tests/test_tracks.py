"""Skill tracks: scoring of a reading, JSON extraction, the money gate. No network."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import tracks

ITEM = {'gold': [{'given': 'Василий', 'patronymic': 'Петров', 'age': '40', 'no': '1'},
                 {'given': 'Агафья', 'patronymic': '', 'age': '35', 'no': '1'},
                 {'given': 'Иван', 'patronymic': '', 'age': '3', 'no': '1'},
                 {'given': 'Иван', 'patronymic': '', 'age': '1', 'no': '1'}]}


def answer(*persons):
    return {'households': [{'no': '1', 'persons': [dict(zip(('given', 'patronymic', 'ages'), p)) for p in persons]}]}


def test_read_full_and_forms():
    o = tracks.score_read(ITEM, answer(('Василій', 'Петровъ', [40]), ('Агафія', '', ['35']),
                                       ('Иоаннъ', '', [3]), ('Иванъ', '', [1])))
    assert (o['gold'], o['name'], o['strict'], o['pat_gold'], o['pat_ok']) == (4, 4, 4, 1, 1)


def test_read_wrong_age_counts_as_name_only_and_each_prediction_once():
    o = tracks.score_read(ITEM, answer(('Василий', 'Иванов', [45]), ('Иван', '', [3])))
    assert (o['name'], o['strict'], o['pat_ok']) == (2, 1, 0)   # one Иван for two gold Иванs


def test_read_empty_or_broken_answer():
    for a in (None, {}, {'households': None}, {'households': [{'persons': [None, {'given': ''}]}]}):
        assert tracks.score_read(ITEM, a)['name'] == 0


def test_parse_json():
    assert tracks.parse_json('Here:\n```json\n{"a": 1}\n```') == {'a': 1}
    assert tracks.parse_json('x {"a": {"b": 2}} y') == {'a': {'b': 2}}
    assert tracks.parse_json('no json') is None


def test_budget_gate():
    b = tracks.Budget(1.0)
    assert b.take(0.6) and not b.take(0.6)
    b.give(0.6, 0.1)
    assert b.take(0.6) and round(b.spent, 2) == 0.1


def test_track_data_is_consistent():
    items = json.load(open(os.path.join(ROOT, 'tracks', 'read', 'items.json'), encoding='utf-8'))['items']
    assert len(items) >= 50 and all(i['gold'] for i in items)
    for place in ('ternivka', 'pushkarna', 'cherep'):
        assert 'household' in tracks.corpus_text(place)

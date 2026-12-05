import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import source  # noqa: E402

ITEMS = json.load(open(os.path.join(ROOT, 'tracks', 'source', 'items.json'), encoding='utf-8'))


def test_labels_fit_the_catalogue():
    for it in ITEMS:
        ids = {e['id'] for e in source.catalog(it['catalog'])}
        assert it['positives'] and set(it['positives']) <= ids
        assert set(it['negatives']) <= ids
        assert not set(it['positives']) & set(it['negatives'])


def test_score_answer():
    it = {'positives': ['A', 'B'], 'negatives': ['X']}
    known = {'A', 'B', 'N', 'X'}
    assert source.score_answer(it, ['A', 'B', 'N'], known)['score'] == 100.0      # an unjudged file costs nothing
    assert source.score_answer(it, ['A', 'N'], known)['score'] == 50.0            # half of the positives
    assert source.score_answer(it, ['A', 'B', 'X', 'Q'], known)['score'] == 50.0  # a wrong file and an invented id
    assert source.score_answer(it, [], known)['score'] == 0.0
    assert source.score_answer(it, ['A', 'A', 'B'], known)['named'] == 2          # repeats count once


def test_rules_keep_the_right_shelf_unjudged():
    assert source.rule_ternivka('ДАКО 280-2-64. 1795. Ревізькі казки поміщицьких селян Черкаського повіту (частина 2)') is None
    assert source.rule_ternivka('ДАКО 280-2-61. 1795. Ревізькі казки шляхти Черкаського повіту') == 'neg'
    assert source.rule_ternivka('ДАКО 280-2-315. 1816. Ревізькі казки поміщицьких селян Звенигородського повіту') == 'neg'
    assert source.rule_cherep('ДАХмО 315-1-12142. 1877. Метричні книги православних церков Вінницького повіту. Села Б-К') == 'neg'
    assert source.rule_cherep('ДАХмО 315-1-12190. 1878. Метричні книги православних церков Вінницького повіту. Села С-Я') is None
    assert source.rule_pushkarna('ДАХО 31-141-18. 1782. Ревізькі казки черкас Ізюмського повіту') == 'neg'
    assert source.rule_pushkarna('ДАХО 31-141-26. 1782. Ревізькі казки черкас Миропільського повіту') is None


def test_village_rule():
    v = {'ours': ['саварк'], 'uezd': ['васильків']}
    assert source.rule_village('ДАКО 280-2-77. 1811. Ревізька казка селян села Яцки Васильківського повіту', v) == 'neg'
    assert source.rule_village('ДАКО 280-2-696 Ревізькі казки поміщицьких селян Черкаського повіту (1834)', v) == 'neg'
    assert source.rule_village('ДАКО 280-2-301. 1816. Ревізькі казки шляхти Васильківського повіту', v) is None
    assert source.rule_village('ДАКО 280-2-846 Ревізькі казки селян графів Браницьких с. Саварки Васильківського повіту (1850)', v) is None


def test_question_count():
    assert len(ITEMS) == 44 and len({it["id"] for it in ITEMS}) == 44


def test_uezd_questions_hide_the_village():
    for it in ITEMS:
        if it.get('kind'):
            titles = ' '.join(e['titles'][0] for e in source.catalog(it['catalog'])).lower()
            assert it['catalog'].endswith('_uezd') and len(it['positives']) >= 2
            assert 'уезд' not in it['questionnaire']['ru'] and 'uezd' not in it['questionnaire']['en']
            name = it['questionnaire']['ru'].split('укр. ')[1].split(')')[0].lower()
            assert name[:5] not in titles

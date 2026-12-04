import copy, glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import score

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TASKS = sorted(glob.glob(os.path.join(ROOT, 'tasks', '*', 'reference.json')))

def load(p): return json.load(open(p, encoding='utf-8'))

def test_there_is_a_task():
    assert TASKS

def test_reference_echo_scores_full():
    for path in TASKS:
        ref = load(path)
        o = score.score(ref, {'people': copy.deepcopy(ref['people'])})
        assert o['score'] == 100.0 and o['clean'], path
        assert o['reference_warnings'] == [] and o['detail_errors'] == 0, path

def test_reference_volumes_and_frames_exist():
    for path in TASKS:
        task = load(os.path.join(os.path.dirname(path), 'task.json'))
        vols = {v['id']: v for v in task['volumes']}
        assert task['task'] == load(path)['task'] == os.path.basename(os.path.dirname(path))
        for slot, p in load(path)['people'].items():
            assert p['status'] in score.STATUSES, (path, slot)
            for e in p.get('evidence', []):
                v = vols.get(e['volume'])
                assert v, (path, slot, e['volume'])
                assert 1 <= e['frame'] <= v['pages'], (path, slot, e['frame'])
                assert e.get('legibility') in (None,) + score.LEGIBILITY
                assert v['layout'] == 'single' or e.get('side') in ('left', 'right'), (path, slot)
                assert 'book_in_set' not in e, 'book_in_set is per person'

def test_task_json_fields():
    for path in TASKS:
        task = load(os.path.join(os.path.dirname(path), 'task.json'))
        assert task['questionnaire']['ru'] and task['questionnaire']['en']
        for v in task['volumes']:
            assert v['layout'] in ('single', 'spread') and v['pages'] > 0
            assert v['commons_file'].startswith('File:') and v['url'].startswith('https://')

def test_versions_agree():
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import fetch_volumes
    assert score.__version__ == fetch_volumes.__version__
    assert f'## {score.__version__} ' in open(os.path.join(ROOT, 'CHANGELOG.md'), encoding='utf-8').read()

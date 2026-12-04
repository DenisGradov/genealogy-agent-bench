"""The simple agent's loop, tools and money limit, with a scripted model. No network."""
import json, os, sys
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'agents'))
import simple_agent as sa

PIL = pytest.importorskip('PIL.Image')
TASK = {'task': 't', 'volumes': [{'id': 'V1', 'year': 1800, 'kind': 'revision', 'layout': 'single',
                                  'pages': 3}]}


@pytest.fixture
def vols(tmp_path):
    d = tmp_path / 'V1'
    d.mkdir()
    for n in (1, 2):
        PIL.new('RGB', (3000, 2000), 'white').save(str(d / f'{n:04d}.jpg'))
    (tmp_path / 'secret.jpg').write_bytes(b'x')
    return sa.Volumes(TASK, str(tmp_path))


class Scripted:
    """Plays a list of turns; each turn is a list of (tool, input). Costs `usd` per call."""

    def __init__(self, turns, tokens=1000):
        self.turns, self.tokens, self.sent, self.notes = list(turns), tokens, [], []

    def results(self, results, note=None):
        self.sent.append(results)
        if note:
            self.notes.append(note)

    def nudge(self, text):
        self.notes.append(text)

    def turn(self, meter):
        meter.add(self.tokens, 0, 0, 100)
        calls = self.turns.pop(0) if self.turns else []
        return [{'id': str(i), 'name': n, 'input': a} for i, (n, a) in enumerate(calls)], '', 'tool_use'


def meter(max_usd=100.0):
    return sa.Meter((1.0, 0.1, 1.25, 5.0), max_usd)


def test_tools(vols):
    text, img, sub = sa.run_tool(vols, 'list_volumes', {})
    assert json.loads(text)[0]['frames_available'] == 2 and img is None
    text, img, sub = sa.run_tool(vols, 'show_page', {'volume': 'V1', 'frame': 1})
    assert max(PIL.open(__import__('io').BytesIO(img)).size) == sa.IMAGE_MAX
    text, img, sub = sa.run_tool(vols, 'zoom', {'volume': 'V1', 'frame': 1, 'x0': 0, 'y0': 0, 'x1': .1, 'y1': .1})
    assert PIL.open(__import__('io').BytesIO(img)).size == (300, 200)


def test_tool_errors_are_text(vols):
    for name, args in [('show_page', {'volume': '..', 'frame': 1}),
                       ('show_page', {'volume': 'V1', 'frame': 3}),      # in the task, not on disk
                       ('show_page', {'volume': 'V1', 'frame': 9}),
                       ('show_page', {'volume': 'V1', 'frame': '../secret'}),
                       ('zoom', {'volume': 'V1', 'frame': 1, 'x0': .5, 'y0': 0, 'x1': .4, 'y1': 1}),
                       ('submit', {'people': 'x'}), ('rm', {}), ('show_page', None)]:
        text, img, sub = sa.run_tool(vols, name, args)
        assert text.startswith('ERROR:') and img is None and sub is None


def test_submit_ends_the_run(vols):
    p = Scripted([[('show_page', {'volume': 'V1', 'frame': 1})],
                  [('submit', {'people': {'F': {'given': 'Иван', 'status': 'likely'}}})]])
    answer, stop, steps = sa.run(p, vols, meter(), 10)
    assert stop == 'submitted' and steps == 2 and answer['people']['F']['given'] == 'Иван'
    assert p.sent[0][0]['image']


def test_step_limit_warns_once_then_stops(vols):
    p = Scripted([[('list_volumes', {})]] * 20)
    answer, stop, steps = sa.run(p, vols, meter(), 5)
    assert answer is None and stop == 'step limit' and steps == 5 and len(p.notes) == 1


def test_step_limit_last_step_may_submit(vols):
    p = Scripted([[('list_volumes', {})]] * 4 + [[('submit', {'people': {}})]])
    answer, stop, steps = sa.run(p, vols, meter(), 5)
    assert stop == 'submitted' and steps == 5


def test_money_limit_is_never_passed(vols):
    m = meter(max_usd=1.0)
    p = Scripted([[('list_volumes', {})]] * 1000, tokens=50000)
    answer, stop, steps = sa.run(p, vols, m, 1000)
    assert answer is None and stop == 'money limit' and m.usd <= 1.0 and len(p.notes) == 1


def test_no_room_for_a_first_call(vols):
    p = Scripted([[('list_volumes', {})]])
    answer, stop, steps = sa.run(p, vols, meter(max_usd=0.01), 10)
    assert stop == 'money limit' and steps == 0


def test_idle_model_stops(vols):
    answer, stop, steps = sa.run(Scripted([]), vols, meter(), 50)
    assert stop == 'no tool calls' and steps == 3


def test_price_is_required():
    assert sa.price_of('claude-opus-5-5', None)[3] == 20.0
    assert sa.price_of('x', '2,0.2,8') == (2.0, 0.2, 2.0, 8.0)
    for model, spec in [('unknown-model', None), ('x', '1,2'), ('x', 'a,b,c')]:
        with pytest.raises(sa.AgentError):
            sa.price_of(model, spec)


def test_instruction_has_the_task_text_and_tools():
    text = sa.instruction(60)
    assert 'submit' in text and 'Status of each ancestor' in text


def test_hidden_reasoning_tokens_are_billed():
    from types import SimpleNamespace as NS
    # completion_tokens leaves reasoning out; total_tokens has it (Gemini, xAI)
    u = NS(prompt_tokens=1228, completion_tokens=1, total_tokens=1282,
           completion_tokens_details=NS(reasoning_tokens=53))
    assert sa.billed_output(u) == 54
    # completion_tokens already includes reasoning (OpenAI): nothing is added twice
    u = NS(prompt_tokens=100, completion_tokens=500, total_tokens=600,
           completion_tokens_details=NS(reasoning_tokens=400))
    assert sa.billed_output(u) == 500
    assert sa.billed_output(NS(prompt_tokens=10, completion_tokens=7)) == 7
    assert sa.exact_cost(NS(cost_in_usd_ticks=10520000)) == 0.001052
    assert sa.exact_cost(NS(prompt_tokens=1)) is None

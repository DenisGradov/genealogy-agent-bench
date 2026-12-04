"""Simple reference agent: the same loop and the same four tools for every model.

Usage:
  python agents/simple_agent.py TASK.json --volumes DIR --out result.json \
      --provider anthropic --model claude-opus-5-5 --max-usd 5
  python agents/simple_agent.py TASK.json --volumes DIR --out result.json \
      --provider openai --model MODEL --price 2.5,0.25,15 --max-usd 2.5
  python agents/simple_agent.py ... --provider compat --base-url URL --api-key-env NAME ...

Tools the model gets: list_volumes, show_page, zoom, submit. Nothing else: no
file system, no network, no reference. The run stops at --max-steps or when
the next call could pass --max-usd; the model is told once to submit.

Money: every call is priced from the usage the API reports. A model without
a built-in price needs --price "input,cached_input,output" in $ per 1M tokens;
the agent refuses to run without a price and without --max-usd.

Keys come from the environment (ANTHROPIC_API_KEY, OPENAI_API_KEY,
GEMINI_API_KEY, or --api-key-env). --keys-file loads KEY=VALUE lines into the
environment of this process; keys are never printed or logged.

Needs: pillow, and anthropic or openai for the provider used.
"""
import argparse
import base64
import io
import json
import os
import sys
import time

__version__ = '1.0'
IMAGE_MAX = 1568          # longest side of every image sent to a model, px
MAX_OUTPUT_TOKENS = 16000
STEP_MARGIN_TOKENS = 8000  # what one more step may add to the prompt (an image and text)

# $ per 1M tokens: input, cached input, cache write, output. Other models: --price.
PRICES = {
    'claude-opus-5-5': (4.0, 0.20, 5.0, 20.0),
    'claude-sonnet-5-5': (2.0, 0.10, 2.5, 10.0),
    'claude-haiku-5-5': (0.50, 0.05, 0.625, 2.50),  # the over-100K-prompt rate, on purpose
    'claude-fable-5-2': (8.0, 0.20, 10.0, 40.0),
    'claude-opus-5': (5.0, 0.50, 6.25, 25.0),
    'claude-opus-4-8': (5.0, 0.50, 6.25, 25.0),
    'claude-opus-4-7': (5.0, 0.50, 6.25, 25.0),
    'claude-opus-4-6': (5.0, 0.50, 6.25, 25.0),
    'claude-sonnet-5': (2.0, 0.20, 2.5, 10.0),
    'claude-sonnet-4-6': (3.0, 0.30, 3.75, 15.0),
    'claude-haiku-4-5': (1.0, 0.10, 1.25, 5.0),
}
GOOGLE_COMPAT_URL = 'https://generativelanguage.googleapis.com/v1beta/openai/'
KEY_ENV = {'anthropic': 'ANTHROPIC_API_KEY', 'openai': 'OPENAI_API_KEY', 'google': 'GEMINI_API_KEY'}

TOOLS = [
    {'name': 'list_volumes',
     'description': 'List the volumes of the task: id, year, kind, layout, number of frames, notes.',
     'parameters': {'type': 'object', 'properties': {}, 'additionalProperties': False}},
    {'name': 'show_page',
     'description': 'Show one frame of a volume as an image (whole frame, reduced to fit).',
     'parameters': {'type': 'object', 'additionalProperties': False, 'required': ['volume', 'frame'],
                    'properties': {'volume': {'type': 'string'},
                                   'frame': {'type': 'integer', 'description': '1-based frame number'}}}},
    {'name': 'zoom',
     'description': 'Show a part of a frame enlarged. The box is given as fractions of the frame: '
                    'x0,y0 = top left, x1,y1 = bottom right, each from 0 to 1.',
     'parameters': {'type': 'object', 'additionalProperties': False,
                    'required': ['volume', 'frame', 'x0', 'y0', 'x1', 'y1'],
                    'properties': {'volume': {'type': 'string'}, 'frame': {'type': 'integer'},
                                   'x0': {'type': 'number'}, 'y0': {'type': 'number'},
                                   'x1': {'type': 'number'}, 'y1': {'type': 'number'}}}},
    {'name': 'submit',
     'description': 'Hand in the final answer and end the run. `people` is the object described in '
                    'the instruction (slots F, M, FF, ... with given, patronymic, surname, status, '
                    'evidence). Call it once.',
     'parameters': {'type': 'object', 'additionalProperties': False, 'required': ['people'],
                    'properties': {'people': {'type': 'object'},
                                   'missing_books': {'type': 'array', 'items': {'type': 'string'}}}}},
]

HARNESS_NOTE = """
## How you work here
You have four tools: list_volumes, show_page, zoom, submit. You cannot open
files yourself; ask for frames with show_page and enlarge parts with zoom.
You do not write result.json: call submit with `people` (and
`missing_books`), the harness writes the file. You have at most {steps} tool
steps and a money limit; when either is nearly spent you are told once, and
you must submit what you have. An answer that is not submitted scores zero.
"""


class AgentError(Exception):
    pass


# ---------- tools ----------

class Volumes:
    """Frames on disk: DIR/<volume id>/NNNN.jpg. Only volumes of the task are reachable."""

    def __init__(self, task, root):
        self.root = root
        self.vols = {v['id']: v for v in task['volumes']}

    def listing(self):
        out = []
        for v in self.vols.values():
            d = os.path.join(self.root, v['id'])
            have = len([f for f in os.listdir(d) if f.endswith('.jpg')]) if os.path.isdir(d) else 0
            out.append({'id': v['id'], 'year': v.get('year'), 'kind': v.get('kind'),
                        'layout': v.get('layout'), 'frames': v['pages'], 'frames_available': have,
                        'notes': v.get('notes', '')})
        return out

    def path(self, volume, frame):
        v = self.vols.get(volume)
        if v is None:
            raise AgentError(f'unknown volume {volume!r}; call list_volumes')
        if not isinstance(frame, int) or isinstance(frame, bool) or not 1 <= frame <= v['pages']:
            raise AgentError(f'frame must be an integer from 1 to {v["pages"]}')
        p = os.path.join(self.root, v['id'], f'{frame:04d}.jpg')
        if not os.path.exists(p):
            raise AgentError(f'frame {frame} of {volume} is not in the volumes folder')
        return p

    def image(self, volume, frame, box=None):
        """JPEG bytes of the frame or of a box of it, longest side at most IMAGE_MAX."""
        from PIL import Image
        im = Image.open(self.path(volume, frame)).convert('RGB')
        if box is not None:
            x0, y0, x1, y1 = box
            if not all(isinstance(t, (int, float)) and not isinstance(t, bool) for t in box):
                raise AgentError('x0, y0, x1, y1 must be numbers')
            if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
                raise AgentError('the box needs 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1')
            w, h = im.size
            im = im.crop((int(x0 * w), int(y0 * h), max(int(x1 * w), int(x0 * w) + 1),
                          max(int(y1 * h), int(y0 * h) + 1)))
        im.thumbnail((IMAGE_MAX, IMAGE_MAX))
        buf = io.BytesIO()
        im.save(buf, 'JPEG', quality=85)
        return buf.getvalue()


def run_tool(volumes, name, args):
    """-> (text, jpeg bytes or None, submitted answer or None). Errors come back as text."""
    try:
        if not isinstance(args, dict):
            raise AgentError('tool input must be an object')
        if name == 'list_volumes':
            return json.dumps(volumes.listing(), ensure_ascii=False), None, None
        if name == 'show_page':
            img = volumes.image(args.get('volume'), args.get('frame'))
            return f"{args['volume']} frame {args['frame']}", img, None
        if name == 'zoom':
            box = tuple(args.get(k) for k in ('x0', 'y0', 'x1', 'y1'))
            img = volumes.image(args.get('volume'), args.get('frame'), box)
            return f"{args['volume']} frame {args['frame']} box {list(box)}", img, None
        if name == 'submit':
            if not isinstance(args.get('people'), dict):
                raise AgentError('submit needs `people`: an object of slots')
            return 'received', None, {'people': args['people'],
                                      'missing_books': args.get('missing_books') or []}
        raise AgentError(f'unknown tool {name!r}')
    except AgentError as e:
        return f'ERROR: {e}', None, None


# ---------- money ----------

class Meter:
    def __init__(self, price, max_usd):
        self.p_in, self.p_cached, self.p_write, self.p_out = price
        self.max_usd = max_usd
        self.usd = 0.0
        self.tokens = {'input': 0, 'cached': 0, 'cache_write': 0, 'output': 0}
        self.last_prompt = 0

    def add(self, input_, cached, write, output):
        self.tokens['input'] += input_
        self.tokens['cached'] += cached
        self.tokens['cache_write'] += write
        self.tokens['output'] += output
        self.last_prompt = input_ + cached + write
        self.usd += (input_ * self.p_in + cached * self.p_cached + write * self.p_write
                     + output * self.p_out) / 1e6

    def next_call_worst(self):
        """Upper bound of one more call: the whole prompt uncached at the dearest input rate."""
        prompt = self.last_prompt + STEP_MARGIN_TOKENS
        return (prompt * max(self.p_in, self.p_write) + MAX_OUTPUT_TOKENS * self.p_out) / 1e6

    def room_for(self, calls):
        return self.usd + calls * self.next_call_worst() <= self.max_usd


# ---------- providers ----------

def billed_output(u):
    """Output tokens a provider bills. Some OpenAI-compatible APIs (Gemini, xAI) leave hidden
    reasoning tokens out of completion_tokens but bill them as output: take them from
    total_tokens or from the reasoning counter, whichever is larger."""
    out = getattr(u, 'completion_tokens', 0) or 0
    prompt = getattr(u, 'prompt_tokens', 0) or 0
    total = getattr(u, 'total_tokens', 0) or 0
    d = getattr(u, 'completion_tokens_details', None)
    reasoning = (getattr(d, 'reasoning_tokens', 0) or 0) if d else 0
    return max(out, total - prompt, out + reasoning if total and total - prompt > out else out)


def exact_cost(u):
    """Dollars as the provider itself states them, when it does (xAI: cost_in_usd_ticks)."""
    ticks = getattr(u, 'cost_in_usd_ticks', None)
    if ticks is None and getattr(u, 'model_extra', None):
        ticks = u.model_extra.get('cost_in_usd_ticks')
    return ticks / 1e10 if isinstance(ticks, (int, float)) else None


class AnthropicProvider:
    """Messages API, manual tool loop, append-only history, automatic prompt caching.
    No fallback model on purpose: a benchmark row must be one model."""

    def __init__(self, model, system, effort=None, api_key_env=None, thinking=None):
        import anthropic
        if api_key_env and not os.environ.get(api_key_env):
            raise AgentError(f'environment variable {api_key_env} is not set')
        self.client = anthropic.Anthropic(api_key=os.environ[api_key_env]) if api_key_env             else anthropic.Anthropic()
        self.model, self.system, self.effort = model, system, effort
        self.thinking = thinking
        self.messages = []
        self.tools = [{'name': t['name'], 'description': t['description'],
                       'input_schema': t['parameters']} for t in TOOLS]

    def start(self, text):
        self.messages.append({'role': 'user', 'content': text})

    def results(self, results, note=None):
        content = []
        for r in results:
            blocks = [{'type': 'text', 'text': r['text']}]
            if r['image']:
                blocks.append({'type': 'image', 'source': {
                    'type': 'base64', 'media_type': 'image/jpeg',
                    'data': base64.standard_b64encode(r['image']).decode('ascii')}})
            content.append({'type': 'tool_result', 'tool_use_id': r['id'], 'content': blocks,
                            'is_error': r['text'].startswith('ERROR:')})
        if note:
            content.append({'type': 'text', 'text': note})
        self.messages.append({'role': 'user', 'content': content})

    def nudge(self, text):
        self.messages.append({'role': 'user', 'content': text})

    def turn(self, meter):
        kw = {'output_config': {'effort': self.effort}} if self.effort else {}
        if self.thinking:
            kw['thinking'] = {'type': self.thinking}
        r = self.client.messages.create(
            model=self.model, max_tokens=MAX_OUTPUT_TOKENS, system=self.system, tools=self.tools,
            cache_control={'type': 'ephemeral'}, messages=self.messages, **kw)
        u = r.usage
        meter.add(u.input_tokens or 0, getattr(u, 'cache_read_input_tokens', 0) or 0,
                  getattr(u, 'cache_creation_input_tokens', 0) or 0, u.output_tokens or 0)
        self.messages.append({'role': 'assistant', 'content': r.content})
        calls = [{'id': b.id, 'name': b.name, 'input': b.input}
                 for b in r.content if b.type == 'tool_use']
        text = ' '.join(b.text for b in r.content if b.type == 'text')
        return calls, text, r.stop_reason


class OpenAIProvider:
    """Chat Completions with tools: OpenAI, Google (its OpenAI-compatible endpoint) and any
    OpenAI-compatible server. Images cannot ride in a tool message, so each one follows in a
    user message."""

    def __init__(self, model, system, base_url=None, api_key_env='OPENAI_API_KEY', new_style=True):
        import openai
        key = os.environ.get(api_key_env)
        if not key:
            raise AgentError(f'environment variable {api_key_env} is not set')
        self.client = openai.OpenAI(api_key=key, base_url=base_url)
        self.model, self.new_style = model, new_style
        self.messages = [{'role': 'system', 'content': system}]
        self.tools = [{'type': 'function', 'function': t} for t in TOOLS]

    def start(self, text):
        self.messages.append({'role': 'user', 'content': text})

    def results(self, results, note=None):
        pictures = []
        for r in results:
            self.messages.append({'role': 'tool', 'tool_call_id': r['id'], 'content': r['text']})
            if r['image']:
                url = 'data:image/jpeg;base64,' + base64.standard_b64encode(r['image']).decode('ascii')
                pictures += [{'type': 'text', 'text': 'Image: ' + r['text']},
                             {'type': 'image_url', 'image_url': {'url': url}}]
        if note:
            pictures.append({'type': 'text', 'text': note})
        if pictures:
            self.messages.append({'role': 'user', 'content': pictures})

    def nudge(self, text):
        self.messages.append({'role': 'user', 'content': text})

    def turn(self, meter):
        limit = {'max_completion_tokens' if self.new_style else 'max_tokens': MAX_OUTPUT_TOKENS}
        r = self.client.chat.completions.create(model=self.model, messages=self.messages,
                                                tools=self.tools, **limit)
        u = r.usage
        details = getattr(u, 'prompt_tokens_details', None)
        cached = (getattr(details, 'cached_tokens', 0) or 0) if details else 0
        before = meter.usd
        meter.add((u.prompt_tokens or 0) - cached, cached, 0, billed_output(u))
        exact = exact_cost(u)
        if exact is not None:
            meter.usd = before + exact
        m = r.choices[0].message
        msg = {'role': 'assistant', 'content': m.content or ''}
        calls = []
        if m.tool_calls:
            msg['tool_calls'] = [{'id': c.id, 'type': 'function',
                                  'function': {'name': c.function.name,
                                               'arguments': c.function.arguments}}
                                 for c in m.tool_calls]
            for c in m.tool_calls:
                try:
                    args = json.loads(c.function.arguments or '{}')
                except ValueError:
                    args = None  # run_tool answers with an error
                calls.append({'id': c.id, 'name': c.function.name, 'input': args})
        self.messages.append(msg)
        return calls, m.content or '', r.choices[0].finish_reason


class OpenAIResponsesProvider:
    """OpenAI Responses API: the newer OpenAI models take function tools together with reasoning
    only here. The conversation is kept on the server (previous_response_id); each turn sends
    the tool outputs, and every image as a user message after them."""

    def __init__(self, model, system, api_key_env='OPENAI_API_KEY'):
        import openai
        key = os.environ.get(api_key_env)
        if not key:
            raise AgentError(f'environment variable {api_key_env} is not set')
        self.client = openai.OpenAI(api_key=key)
        self.model, self.system, self.prev, self.pending = model, system, None, []
        self.tools = [{'type': 'function', 'name': t['name'], 'description': t['description'],
                       'parameters': t['parameters']} for t in TOOLS]

    def start(self, text):
        self.pending = [{'role': 'user', 'content': text}]

    def results(self, results, note=None):
        items, pictures = [], []
        for r in results:
            items.append({'type': 'function_call_output', 'call_id': r['id'], 'output': r['text']})
            if r['image']:
                url = 'data:image/jpeg;base64,' + base64.standard_b64encode(r['image']).decode('ascii')
                pictures += [{'type': 'input_text', 'text': 'Image: ' + r['text']},
                             {'type': 'input_image', 'image_url': url}]
        if note:
            pictures.append({'type': 'input_text', 'text': note})
        if pictures:
            items.append({'role': 'user', 'content': pictures})
        self.pending = items

    def nudge(self, text):
        self.pending = [{'role': 'user', 'content': text}]

    def turn(self, meter):
        r = self.client.responses.create(model=self.model, instructions=self.system, input=self.pending,
                                         tools=self.tools, max_output_tokens=MAX_OUTPUT_TOKENS,
                                         previous_response_id=self.prev)
        self.prev = r.id
        u = r.usage
        d = getattr(u, 'input_tokens_details', None)
        cached = (getattr(d, 'cached_tokens', 0) or 0) if d else 0
        meter.add((u.input_tokens or 0) - cached, cached, 0, u.output_tokens or 0)
        calls, text = [], ''
        for item in r.output:
            if item.type == 'function_call':
                try:
                    args = json.loads(item.arguments or '{}')
                except ValueError:
                    args = None
                calls.append({'id': item.call_id, 'name': item.name, 'input': args})
            elif item.type == 'message':
                text += ' '.join(c.text for c in item.content if getattr(c, 'type', '') == 'output_text')
        return calls, text, r.status


# ---------- the loop ----------

def run(provider, volumes, meter, max_steps, log=lambda rec: None):
    """-> (answer or None, stop reason, steps). One provider call per step."""
    answer, stop, warned, idle = None, None, False, 0
    step = 0
    while True:
        if not meter.room_for(1):
            stop = 'money limit'
            break
        step += 1
        calls, text, why = provider.turn(meter)
        log({'step': step, 'calls': [{'name': c['name'], 'input': c['input']} for c in calls],
             'text': text[:2000], 'stop_reason': why, 'usd': round(meter.usd, 4),
             'prompt_tokens': meter.last_prompt})
        if why == 'refusal':
            stop = 'refusal'
            break
        results = []
        for c in calls:
            out, img, sub = run_tool(volumes, c['name'], c['input'])
            if sub is not None:
                answer = sub
            results.append({'id': c['id'], 'text': out, 'image': img})
        if answer is not None:
            stop = 'submitted'
            break
        if warned:
            stop = stop or 'no answer after the warning'
            break
        last = step >= max_steps - 1 or not meter.room_for(2)
        note = None
        if last:
            warned = True
            stop = 'step limit' if step >= max_steps - 1 else 'money limit'
            note = 'Limit reached. Call submit now with what you have; this is your last step.'
        if calls:
            idle = 0
            provider.results(results, note)
        else:
            idle += 1
            if idle >= 3:
                stop = 'no tool calls'
                break
            provider.nudge(note or 'Use the tools. When you are done, call submit.')
    return answer, stop, step


def load_keys(path):
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            k, v = line.split('=', 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def price_of(model, spec):
    if spec:
        try:
            p = [float(x) for x in spec.split(',')]
        except ValueError:
            p = []
        if len(p) != 3 or min(p) < 0:
            raise AgentError('--price is "input,cached_input,output" in $ per 1M tokens')
        return (p[0], p[1], p[0], p[2])
    if model in PRICES:
        return PRICES[model]
    raise AgentError(f'no built-in price for {model}; give --price "input,cached_input,output"')


def instruction(steps):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return open(os.path.join(here, 'AGENT.md'), encoding='utf-8').read() + HARNESS_NOTE.format(steps=steps)


def make_provider(a, system):
    if a.provider == 'anthropic':
        return AnthropicProvider(a.model, system, a.effort, a.api_key_env, a.thinking)
    if a.provider == 'openai':
        if a.base_url:   # an OpenAI-style server of someone else: Chat Completions
            return OpenAIProvider(a.model, system, a.base_url, a.api_key_env or KEY_ENV['openai'])
        return OpenAIResponsesProvider(a.model, system, a.api_key_env or KEY_ENV['openai'])
    if a.provider == 'google':
        return OpenAIProvider(a.model, system, a.base_url or GOOGLE_COMPAT_URL,
                              a.api_key_env or KEY_ENV['google'], new_style=False)
    if not a.base_url or not a.api_key_env:
        raise AgentError('--provider compat needs --base-url and --api-key-env')
    return OpenAIProvider(a.model, system, a.base_url, a.api_key_env, new_style=False)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('task', help='path to task.json')
    ap.add_argument('--volumes', required=True, help='folder with <volume id>/NNNN.jpg')
    ap.add_argument('--out', required=True, help='where to write result.json')
    ap.add_argument('--provider', required=True, choices=('anthropic', 'openai', 'google', 'compat'))
    ap.add_argument('--model', required=True)
    ap.add_argument('--max-usd', type=float, required=True, help='hard money limit of this run')
    ap.add_argument('--max-steps', type=int, default=60)
    ap.add_argument('--price', help='"input,cached_input,output" $ per 1M tokens')
    ap.add_argument('--base-url')
    ap.add_argument('--api-key-env', help='name of the environment variable with the key')
    ap.add_argument('--keys-file', help='KEY=VALUE file loaded into the environment')
    ap.add_argument('--effort', help='anthropic only: low, medium, high, xhigh, max')
    ap.add_argument('--thinking', choices=('adaptive',),
                    help='anthropic only: needed on models where thinking is off unless asked for')
    a = ap.parse_args(argv)
    try:
        if a.max_usd <= 0 or a.max_steps < 2:
            raise AgentError('--max-usd must be positive and --max-steps at least 2')
        if a.keys_file:
            load_keys(a.keys_file)
        task = json.load(open(a.task, encoding='utf-8'))
        meter = Meter(price_of(a.model, a.price), a.max_usd)
        provider = make_provider(a, instruction(a.max_steps))
    except AgentError as e:
        print(f'ERROR: {e}')
        return 2
    shown = {k: task[k] for k in ('task', 'root', 'questionnaire', 'frame') if k in task}
    provider.start('task.json (volumes: call list_volumes):\n' + json.dumps(shown, ensure_ascii=False, indent=1))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    log_path = os.path.splitext(a.out)[0] + '.log.jsonl'
    t0 = time.time()
    error = None
    with open(log_path, 'w', encoding='utf-8') as lf:
        def log(rec):
            rec['seconds'] = round(time.time() - t0, 1)
            lf.write(json.dumps(rec, ensure_ascii=False) + '\n')
            lf.flush()
            print(f"step {rec['step']:>3}  ${rec['usd']:.3f}  "
                  + ', '.join(c['name'] for c in rec['calls']), flush=True)
        try:
            answer, stop, steps = run(provider, Volumes(task, a.volumes), meter, a.max_steps, log)
        except Exception as e:  # an API failure ends the run; what was spent is still reported
            answer, stop, steps = None, 'error', None
            error = f'{e.__class__.__name__}: {str(e)[:300]}'
    result = {'task': task['task'], 'system': f'simple_agent/{__version__} {a.provider}:{a.model}',
              'cost_usd': round(meter.usd, 4), 'minutes': round((time.time() - t0) / 60, 1),
              'people': (answer or {}).get('people', {}),
              'missing_books': (answer or {}).get('missing_books', []),
              'run': {'stop': stop, 'steps': steps, 'max_steps': a.max_steps, 'max_usd': a.max_usd,
                      'tokens': meter.tokens, 'image_max_px': IMAGE_MAX, 'effort': a.effort,
                      'thinking': a.thinking,
                      'error': error}}
    json.dump(result, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"{stop}: {len(result['people'])} slots, ${result['cost_usd']}, {result['minutes']} min -> {a.out}")
    return 0 if answer is not None else 1


if __name__ == '__main__':
    sys.exit(main())

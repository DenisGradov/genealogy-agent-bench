"""Draw the result charts into charts/*.png from the stored results.

Usage: python tools/charts.py

  whole.png       end-to-end score per system, ranked, lowest-highest run, floor line
  cost.png        end-to-end score against dollars per task (log), with the frontier
  profile.png     Find, Read, Link, Honest side by side, same order of systems
  generations.png Read and Link along the generations of one model line

Colour is the maker of a model (blue, orange, aqua; validated for colour-blind
readers); every mark carries its name or value as text. Needs matplotlib.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import matplotlib  # noqa: E402
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import profile as prof  # noqa: E402
import score  # noqa: E402

INK, INK2, GRID, SURFACE = '#191919', '#666666', '#e6e6e6', '#ffffff'
MAKER = {'Anthropic': '#257de0', 'OpenAI': '#f47230', 'Google': '#00b894', 'DeepSeek': '#f2a600',
         'xAI': '#ee7fac', 'Other makers': '#008a17'}
OUT = os.path.join(ROOT, 'charts')
MIN_RUNS = 3      # fewer end-to-end runs than this: the bar is drawn hollow
MIN_TASKS = 25    # fewer tasks than this: hollow too, and the label says how many
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'text.color': INK,
                     'axes.edgecolor': GRID, 'axes.labelcolor': INK2, 'xtick.color': INK2,
                     'ytick.color': INK, 'axes.spines.top': False, 'axes.spines.right': False,
                     'figure.facecolor': SURFACE, 'axes.facecolor': SURFACE, 'savefig.dpi': 200})


MAKERS = ['Anthropic', 'OpenAI', 'Google', 'DeepSeek', 'xAI', 'Other makers']   # fixed colour order
PRETTY = {'gpt-6.2-sol': 'GPT-6.2 Sol', 'gpt-6-luna': 'GPT-6 Luna', 'gpt-5.4': 'GPT-5.4', 'gpt-5': 'GPT-5', 'gpt-4o': 'GPT-4o',
          'gemini-4-carbon': 'Gemini 4 Carbon', 'gemini-3.8-flash': 'Gemini 3.8 Flash',
          'gemini-3.1-pro-preview': 'Gemini 3.1 Pro', 'deepseek-flash': 'DeepSeek Flash', 'deepseek-v4-pro': 'DeepSeek V4 Pro',
          'grok-4.7': 'Grok 4.7', 'grok-4.3': 'Grok 4.3', 'qwen4-max': 'Qwen 4 Max', 'kimi-k3.1-pro': 'Kimi K3.1 Pro',
          'glm-5.4': 'GLM 5.4', 'gemini-4-neon': 'Gemini 4 Neon', 'gemini-4-hydrogen': 'Gemini 4 Hydrogen',
          'grok-4.6': 'Grok 4.6', 'grok-4.5': 'Grok 4.5', 'composer-2.5': 'Composer 2.5', 'gpt-6.2-astra': 'GPT-6.2 Astra',
          'deephoard-core-0.4dev_opus-5.5': 'DeepHoard Core 0.4-dev (Opus 5.5)',
          'deephoard-core-0.5_opus-5.5': 'DeepHoard Core 0.5 (Opus 5.5)',
          'deephoard-core-0.5_gpt-6.2-astra': 'DeepHoard Core 0.5 (GPT-6.2 Astra via Codex)', 'mistral-large-4-0': 'Mistral Large 4', 'hy4': 'Tencent HY4', 'minimax-m4': 'MiniMax M4'}


def base(name):
    """The model inside a system name: codex-cli_gpt-6.2-astra -> gpt-6.2-astra."""
    return name.split('_', 1)[1] if name.startswith(('codex-cli_', 'antigravity_', 'cursor_')) else name


def maker(name):
    n = base(name)
    if name.startswith('deephoard'):
        return 'OpenAI' if 'gpt' in name else 'Anthropic'      # by the model the engine drives
    for prefix, who in (('claude', 'Anthropic'), ('gpt', 'OpenAI'), ('o3', 'OpenAI'), ('gemini', 'Google'),
                        ('deepseek', 'DeepSeek'), ('grok', 'xAI')):
        if n.startswith(prefix):
            return who
    return 'Other makers'


def label(name):
    system = {'codex-cli_': 'Codex CLI', 'antigravity_': 'Antigravity', 'cursor_': 'Cursor'}
    for prefix, product in system.items():
        if name.startswith(prefix):
            return f'{product} + {label(base(name))}'
    if name in PRETTY:
        return PRETTY[name]
    if name.startswith('claude-') and '.' in name:      # app-reported names: claude-opus-5.5
        name = name.replace('.', '-')
    n = re.sub(r'^claude-', '', name).replace('_effort-high', ' (high effort)')
    m = re.fullmatch(r'(opus|sonnet|haiku|fable)-(\d+)-(\d+)(.*)', n)
    if m:
        return f'{m.group(1).capitalize()} {m.group(2)}.{m.group(3)}{m.group(4)}'
    m = re.fullmatch(r'gpt-(.+)', n)
    return 'GPT-' + m.group(1).replace('-', ' ').title() if m else n


def run_scores(name):
    """Score of each end-to-end run number of a system, over the tasks it has."""
    per = {}
    for p in glob.glob(os.path.join(ROOT, 'results', '*' + name, '*', 'run*.json')):
        r = json.load(open(p, encoding='utf-8'))
        if (r.get('run') or {}).get('stop') == 'error':
            continue
        o = score.score(json.load(open(os.path.join(ROOT, 'tasks', r['task'], 'reference.json'), encoding='utf-8')), r)
        n = int(re.search(r'run(\d+)', os.path.basename(p)).group(1))
        a = per.setdefault(n, [0.0, 0])
        a[0] += o['points']
        a[1] += o['slots']
    return [100 * a / b for a, b in per.values() if b]


NEED = {'find': ('runs', MIN_RUNS), 'honest': ('runs', MIN_RUNS), 'read': ('frames', 21), 'link': ('link_runs', 31)}


def enough(r, k):
    """A score is drawn only when it rests on enough items."""
    field, n = NEED[k]
    return r[field] >= n


def full(r):
    """Enough end-to-end runs and tasks to stand beside the others."""
    return r['runs'] >= MIN_RUNS and r['tasks'] >= MIN_TASKS


def footer(fig, text):
    fig.text(0.01, 0.01, text, fontsize=7.5, color=INK2, ha='left', va='bottom')


def legend(ax, makers, **kw):
    hs = [plt.Line2D([], [], marker='s', ls='', ms=8, color=MAKER[m], label=m) for m in makers]
    ax.legend(handles=hs, frameon=False, fontsize=9, **kw)


def chart_whole(rows, stamp):
    """Two fair pictures: models on the full task set, and every system on the same six tasks."""
    import compare
    full_rows = sorted([r for r in rows if r['whole'] is not None and full(r)], key=lambda r: r['whole'])
    data = compare.load()
    title6, tasks6 = compare.SETS[0]
    six = []
    for name, by in data.items():
        if all(t in by for t in tasks6):
            slots = sum(by[t][0][0]['slots'] for t in tasks6)
            pts = sum(sum(o['points'] for o, _ in by[t]) / len(by[t]) for t in tasks6)
            six.append((100 * pts / slots, name.replace('simple-agent_', '')))
    six.sort()
    h1, h2 = 0.5 * len(full_rows) + 1.2, 0.5 * len(six) + 1.2
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8.6, h1 + h2 + 0.9), gridspec_kw={'height_ratios': [h1, h2]})
    for i, r in enumerate(full_rows):
        c = MAKER[maker(r['name'])]
        a1.barh(i, r['whole'], height=0.55, color=c)
        rs = run_scores(r['name'])
        if len(rs) > 1:
            a1.plot([min(rs), max(rs)], [i, i], color=INK, lw=1.2, solid_capstyle='butt')
        a1.text(max([r['whole']] + rs) + 1.5, i, f"{r['whole']:.1f}", va='center', fontsize=9.5)
    a1.set_yticks(range(len(full_rows)), [label(r['name']) + (' (1 run)' if r['runs'] < 3 * r['tasks'] else '')
                                          for r in full_rows])
    a1.axvline(8.3, color=INK2, lw=1, ls=(0, (3, 3)))
    a1.text(9.5, -0.8, "8.3: father's name taken from the patronymic, no book opened", fontsize=7.5, color=INK2, va='center')
    a1.set_ylim(-1.15, len(full_rows) - 0.4)
    a1.set_title('Models in the same simple agent: all 31 tasks, three runs each unless marked', loc='left', fontsize=10.5, fontweight='bold')
    for i, (v, name) in enumerate(six):
        c = MAKER[maker(name)]
        system = base(name) != name or name.startswith('deephoard')
        a2.barh(i, v, height=0.55, color=c, hatch='///' if system else None, edgecolor=SURFACE if system else c, linewidth=0)
        a2.text(v + 1.5, i, f'{v:.1f}', va='center', fontsize=9.5)
    a2.set_yticks(range(len(six)), [label(n) for _, n in six])
    a2.set_ylim(-0.7, len(six) - 0.4)
    a2.set_title('The same six tasks. Hatched: a product or engine, one run',
                 loc='left', fontsize=10.5, fontweight='bold')
    a2.set_xlabel('End-to-end score, % of the provable ancestors (wrong ancestors subtract)')
    for ax in (a1, a2):
        ax.set_xlim(0, 100)
        ax.xaxis.grid(True, color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
    used = [m for m in MAKERS if m in {maker(r['name']) for r in full_rows} | {maker(n) for _, n in six}]
    legend(a2, used, loc='lower right')
    footer(fig, stamp + '.\n' + 'Black line: lowest to highest run. Six tasks: ' + ', '.join(tasks6) + '.')
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(os.path.join(OUT, 'whole.png'))
    plt.close(fig)


def chart_cost(rows, stamp):
    pts = [r for r in rows if r['whole'] is not None and r.get('usd_task')]
    fig, ax = plt.subplots(figsize=(8, 5.2))
    best, front = -1, []
    for r in sorted([p for p in pts if full(p)], key=lambda r: r['usd_task']):
        if r['whole'] > best:
            best = r['whole']
            front.append(r)
    ax.step([r['usd_task'] for r in front], [r['whole'] for r in front], where='post', color=INK2, lw=1.2,
            ls=(0, (4, 3)), zorder=1)
    for r in pts:
        c = MAKER[maker(r['name'])]
        solid = full(r)
        ax.scatter(r['usd_task'], r['whole'], s=70, color=c if solid else SURFACE, edgecolor=c, linewidth=1.5, zorder=3)
        below = maker(r['name']) == 'DeepSeek'
        left = r['usd_task'] > 2.8
        ax.annotate(label(r['name']), (r['usd_task'], r['whole']), xytext=(-7 if left else 7, 7 if base(r['name']) != r['name'] else -14 if (below or left) else 6),
                    textcoords='offset points', fontsize=8.5, ha='right' if left else 'left')
    ax.set_xscale('log')
    ax.set_xticks([0.1, 0.2, 0.5, 1, 2, 5])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlim(0.08, 6)
    ax.set_xlabel('Dollars per task (log scale)')
    ax.set_ylabel('End-to-end score, %')
    ax.set_ylim(-3, 100)
    ax.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f'${v:g}'))
    ax.set_title('Score against cost', loc='left', fontsize=12, fontweight='bold')
    legend(ax, [m for m in MAKERS if m in {maker(r['name']) for r in pts}], loc='upper left')
    footer(fig, stamp + '.\n' + 'Dashed line: the best score at each price among complete entries. '
                f'Hollow point: fewer than {MIN_RUNS} runs or {MIN_TASKS} tasks.')
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(os.path.join(OUT, 'cost.png'))
    plt.close(fig)


def chart_profile(rows, stamp):
    skills = [('find', 'Find the pages'), ('read', 'Read the handwriting'), ('link', 'Link the people'), ('honest', 'Honest claims')]
    ok = lambda r: [r[k] for k, _ in skills if r[k] is not None and enough(r, k)]  # noqa: E731
    rows = [r for r in rows if len(ok(r)) >= 2]
    key = lambda r: -sum(ok(r)) / len(ok(r))  # noqa: E731
    rows = sorted(rows, key=key)[::-1]
    fig, axes = plt.subplots(1, 4, figsize=(12, 0.4 * len(rows) + 1.7), sharey=True)
    for ax, (k, title) in zip(axes, skills):
        for i, r in enumerate(rows):
            if r[k] is None or not enough(r, k):
                ax.text(2, i, 'not measured' if r[k] is None else 'too few runs', va='center', fontsize=7.5,
                        color=INK2, style='italic')
                continue
            ax.barh(i, r[k], height=0.55, color=MAKER[maker(r['name'])])
            ax.text(r[k] + 2, i, f'{r[k]:.0f}', va='center', fontsize=8.5)
        ax.set_xlim(0, 112)
        ax.set_xticks([0, 50, 100])
        ax.xaxis.grid(True, color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
        ax.set_title(title, loc='left', fontsize=10.5, fontweight='bold')
    axes[0].set_yticks(range(len(rows)), [label(r['name']) for r in rows])
    legend(axes[-1], [m for m in MAKERS if m in {maker(r['name']) for r in rows}], loc='lower right')
    footer(fig, f'{stamp}. Each score 0-100. Find and Honest come from end-to-end runs; Read: the same 21 frames for every system; Link: the same 31 tasks, one run.')
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(os.path.join(OUT, 'profile.png'))
    plt.close(fig)


def chart_generations(rows, stamp):
    by = {r['name']: r for r in rows}
    lines = {'Haiku': ['claude-haiku-4-5', 'claude-haiku-5-5'],
             'Sonnet': ['claude-sonnet-4-6', 'claude-sonnet-5-5'],
             'Opus': ['claude-opus-4-6', 'claude-opus-4-8', 'claude-opus-5-5']}
    styles = {'Haiku': ('o', (0, (1, 2))), 'Sonnet': ('s', (0, (4, 2))), 'Opus': ('D', 'solid')}
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.2), sharey=True)
    for ax, (k, title, need) in zip(axes, [('read', 'Read the handwriting', 'frames'), ('link', 'Link the people', 'link_runs')]):
        for name, ids in lines.items():
            xs, ys = [], []
            for j, i in enumerate(ids):
                r = by.get(i)
                if r and r[k] is not None and enough(r, k):
                    xs.append(j if name == 'Opus' else j * 2)
                    ys.append(r[k])
                    up = name != 'Sonnet'
                    ax.annotate(f"{label(i)}: {r[k]:.0f}", (xs[-1], ys[-1]), xytext=(0, 9 if up else -15),
                                textcoords='offset points', ha='center', fontsize=8)
            m, ls = styles[name]
            ax.plot(xs, ys, marker=m, ms=7, lw=2, ls=ls, color=MAKER['Anthropic'], label=name)
        ax.set_xlim(-0.5, 2.5)
        ax.set_ylim(0, 108)
        ax.set_xticks([0, 2], ['older', 'newest'])
        ax.yaxis.grid(True, color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
        ax.set_title(title, loc='left', fontsize=10.5, fontweight='bold')
    axes[0].set_ylabel('Score, %')
    axes[1].legend(frameon=False, fontsize=9, loc='lower right')
    footer(fig, f'{stamp}. Claude lines by generation, each model at its default effort.')
    fig.tight_layout(rect=(0, 0.045, 1, 1))
    fig.savefig(os.path.join(OUT, 'generations.png'))
    plt.close(fig)


def stamp():
    ts = json.load(open(os.path.join(ROOT, 'tasks', 'TASKSET.json'), encoding='utf-8'))['version']
    files = glob.glob(os.path.join(ROOT, 'results', '*', '*', 'run*.json')) + glob.glob(os.path.join(ROOT, 'tracks_results', '*', '*', '*'))
    import datetime
    day = datetime.date.fromtimestamp(max(os.path.getmtime(f) for f in files)).isoformat() if files else '?'
    return f'genealogy-agent-bench, scorer {score.__version__}, task set {ts}, runs up to {day}'


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = [r for r in prof.build_rows() if not r['name'].startswith('baseline')]
    s = stamp()
    chart_whole(rows, s)
    chart_cost(rows, s)
    chart_profile([r for r in rows if 'effort' not in r['name']], s)
    chart_generations(rows, s)
    print('wrote', ', '.join(sorted(os.listdir(OUT))))
    return 0


if __name__ == '__main__':
    sys.exit(main())

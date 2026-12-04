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
MAKER = {'Anthropic': '#257de0', 'OpenAI': '#f47230', 'DeepSeek': '#00b894'}
OUT = os.path.join(ROOT, 'charts')
MIN_RUNS = 3      # fewer end-to-end runs than this: the bar is drawn hollow
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'text.color': INK,
                     'axes.edgecolor': GRID, 'axes.labelcolor': INK2, 'xtick.color': INK2,
                     'ytick.color': INK, 'axes.spines.top': False, 'axes.spines.right': False,
                     'figure.facecolor': SURFACE, 'axes.facecolor': SURFACE, 'savefig.dpi': 200})


def maker(name):
    return 'Anthropic' if name.startswith('claude') else 'OpenAI' if name.startswith(('gpt', 'o3')) else 'DeepSeek'


def label(name):
    n = re.sub(r'^claude-', '', name).replace('_effort-high', ' (high effort)')
    m = re.fullmatch(r'(opus|sonnet|haiku|fable)-(\d+)-(\d+)(.*)', n)
    return f'{m.group(1).capitalize()} {m.group(2)}.{m.group(3)}{m.group(4)}' if m else n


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


NEED = {'find': ('runs', MIN_RUNS), 'honest': ('runs', MIN_RUNS), 'read': ('frames', 60), 'link': ('link_runs', 31)}


def enough(r, k):
    """A score is drawn only when it rests on enough items."""
    field, n = NEED[k]
    return r[field] >= n


def footer(fig, text):
    fig.text(0.01, 0.01, text, fontsize=7.5, color=INK2, ha='left', va='bottom')


def legend(ax, makers, **kw):
    hs = [plt.Line2D([], [], marker='s', ls='', ms=8, color=MAKER[m], label=m) for m in makers]
    ax.legend(handles=hs, frameon=False, fontsize=9, **kw)


def chart_whole(rows, stamp):
    rows = sorted([r for r in rows if r['whole'] is not None], key=lambda r: r['whole'])
    fig, ax = plt.subplots(figsize=(8, 0.42 * len(rows) + 1.6))
    for i, r in enumerate(rows):
        solid = r['runs'] >= MIN_RUNS
        c = MAKER[maker(r['name'])]
        ax.barh(i, r['whole'], height=0.55, color=c if solid else SURFACE, edgecolor=c, linewidth=1.2)
        rs = run_scores(r['name'])
        if len(rs) > 1:
            ax.plot([min(rs), max(rs)], [i, i], color=INK, lw=1.2, solid_capstyle='butt')
        ax.text(max(r['whole'], max(rs) if rs else 0) + 1.2, i, f"{r['whole']:.1f}", va='center', fontsize=9.5)
    ax.axvline(8.3, color=INK2, lw=1, ls=(0, (3, 3)))
    ax.text(9.5, -0.82, "8.3: father's name taken from the patronymic, no book opened", fontsize=7.5,
            color=INK2, va='center')
    ax.set_ylim(-1.15, len(rows) - 0.4)
    ax.set_yticks(range(len(rows)), [label(r['name']) for r in rows])
    ax.set_xlim(0, 100)
    ax.set_xlabel('End-to-end score, % of the provable ancestors (wrong ancestors subtract)')
    ax.xaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    ax.set_title('Whole task: find the ancestors in the scanned volumes', loc='left', fontsize=12, fontweight='bold')
    legend(ax, sorted({maker(r['name']) for r in rows}), loc='lower right')
    footer(fig, f'{stamp}. Hollow bar: fewer than {MIN_RUNS} runs. Black line: lowest to highest run.')
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    fig.savefig(os.path.join(OUT, 'whole.png'))
    plt.close(fig)


def chart_cost(rows, stamp):
    pts = [r for r in rows if r['whole'] is not None and r.get('usd_task')]
    fig, ax = plt.subplots(figsize=(8, 5.2))
    best, front = -1, []
    for r in sorted(pts, key=lambda r: r['usd_task']):
        if r['whole'] > best:
            best = r['whole']
            front.append(r)
    ax.step([r['usd_task'] for r in front], [r['whole'] for r in front], where='post', color=INK2, lw=1.2,
            ls=(0, (4, 3)), zorder=1)
    for r in pts:
        c = MAKER[maker(r['name'])]
        solid = r['runs'] >= MIN_RUNS
        ax.scatter(r['usd_task'], r['whole'], s=70, color=c if solid else SURFACE, edgecolor=c, linewidth=1.5, zorder=3)
        below = maker(r['name']) != 'Anthropic'
        ax.annotate(label(r['name']), (r['usd_task'], r['whole']), xytext=(7, -13 if below else 5),
                    textcoords='offset points', fontsize=8.5)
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
    legend(ax, sorted({maker(r['name']) for r in pts}), loc='upper left')
    footer(fig, f'{stamp}. Dashed line: the best score at each price. Hollow point: fewer than {MIN_RUNS} runs.')
    fig.tight_layout(rect=(0, 0.035, 1, 1))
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
    legend(axes[-1], sorted({maker(r['name']) for r in rows}), loc='lower right')
    footer(fig, f'{stamp}. Each score 0-100. Find and Honest come from end-to-end runs; Read: 85 frames; Link: 31 tasks, one run.')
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

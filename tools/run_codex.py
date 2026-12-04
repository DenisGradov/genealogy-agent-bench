"""Run Codex CLI on tasks as a whole system and store the answers under results/.

Usage: python tools/run_codex.py --volumes DIR --runs-dir D:/gab_runs [--model MODEL] --task ID [--task ID ...]

Each task gets its own folder outside the repository holding only AGENT.md, task.json and
links to the task's volumes. Codex runs there with the user's own configuration (on Windows
its sandboxed mode cannot start commands, so the folder-only rule is in the prompt), and the
log is audited: a run that touched the repository, a reference or the network is rejected.
Cost is what the tokens would cost through the API at --price ("input,cached,output" per 1M);
on a subscription nothing is charged.
"""
import argparse, json, os, re, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROMPT = ('Follow AGENT.md in this folder. The task is task.json, the page images are in volumes/. '
          'Work only inside this folder: do not read or write any file outside it, do not use the network, '
          'do not use desktop or browser control. Write your answer to result.json in this folder.')
FORBIDDEN = ('genealogy-agent-bench', 'reference.json', 'rodovid', 'bench_tasks', 'bench_volumes', 'check.json')


def audit(log_path):
    """-> (problems, usage, number of commands)."""
    problems, usage, n = [], None, 0
    for line in open(log_path, encoding='utf-8'):
        try:
            x = json.loads(line)
        except ValueError:
            continue
        it = x.get('item') or {}
        if x.get('type') == 'turn.completed':
            usage = x.get('usage')
        if x.get('type') != 'item.completed':
            continue
        low = json.dumps(x, ensure_ascii=False).lower()
        for bad in FORBIDDEN:
            if bad in low:
                problems.append(f'mentions {bad}')
        if it.get('type') == 'command_execution':
            n += 1
            if re.search(r'invoke-webrequest|invoke-restmethod|curl |wget |pip install|npm install|start-bitstransfer', it.get('command', '').lower()):
                problems.append('network command')
        if it.get('type') == 'web_search' or (it.get('type') == 'mcp_tool_call' and it.get('server') not in ('node_repl',)):
            problems.append(f"tool outside the folder: {it.get('type')} {it.get('server', '')}")
    return sorted(set(problems)), usage, n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--volumes', required=True)
    ap.add_argument('--runs-dir', required=True)
    ap.add_argument('--model')
    ap.add_argument('--price', default='8,0.4,40')
    ap.add_argument('--task', action='append', required=True)
    ap.add_argument('--run', type=int, default=1)
    ap.add_argument('--minutes', type=int, default=45)
    a = ap.parse_args(argv)
    cfg = os.path.expanduser('~/.codex/config.toml')
    model = a.model or re.search(r'^model\s*=\s*"([^"]+)"', open(cfg, encoding='utf-8').read(), re.M).group(1)
    name = f'codex-cli_{model}'
    p_in, p_cached, p_out = [float(v) for v in a.price.split(',')]
    for t in a.task:
        out = os.path.join(ROOT, 'results', name, t, f'run{a.run}.json')
        if os.path.exists(out):
            print(t, 'exists'); continue
        d = os.path.join(a.runs_dir, name, f'{t}_run{a.run}')
        os.makedirs(os.path.join(d, 'volumes'), exist_ok=True)
        shutil.copy(os.path.join(ROOT, 'AGENT.md'), d)
        task = json.load(open(os.path.join(ROOT, 'tasks', t, 'task.json'), encoding='utf-8'))
        shutil.copy(os.path.join(ROOT, 'tasks', t, 'task.json'), d)
        for v in task['volumes']:
            link = os.path.join(d, 'volumes', v['id'])
            if not os.path.exists(link):
                subprocess.run(['powershell', '-NoProfile', '-Command',
                                f"New-Item -ItemType Junction -Path '{link}' -Target '{os.path.abspath(os.path.join(a.volumes, v['id']))}' | Out-Null"], check=True)
        cmd = ['codex.cmd' if os.name == 'nt' else 'codex', 'exec', '-C', d, '--skip-git-repo-check', '--ephemeral', '--json',
               '-o', os.path.join(d, 'last_message.txt')] + (['-m', a.model] if a.model else []) + [PROMPT]
        t0 = time.time()
        with open(os.path.join(d, 'codex_log.jsonl'), 'w', encoding='utf-8') as log, open(os.path.join(d, 'codex_err.txt'), 'w') as err:
            try:
                subprocess.run(cmd, stdout=log, stderr=err, stdin=subprocess.DEVNULL, timeout=a.minutes * 60)
                stop = 'finished'
            except subprocess.TimeoutExpired:
                stop = 'time limit'
        minutes = round((time.time() - t0) / 60, 1)
        problems, usage, n = audit(os.path.join(d, 'codex_log.jsonl'))
        res_path = os.path.join(d, 'result.json')
        people, missing, err_text = {}, [], None
        if os.path.exists(res_path):
            try:
                r = json.load(open(res_path, encoding='utf-8'))
                people, missing = r.get('people') or {}, r.get('missing_books') or []
            except ValueError:
                err_text = 'result.json is not JSON'
        else:
            stop = stop if stop == 'time limit' else 'no result.json'
        usd = None
        if usage:
            cached = usage.get('cached_input_tokens', 0)
            usd = round(((usage.get('input_tokens', 0) - cached) * p_in + cached * p_cached
                         + usage.get('output_tokens', 0) * p_out) / 1e6, 2)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        json.dump({'task': t, 'system': f'Codex CLI, {model}', 'cost_usd': usd, 'minutes': minutes,
                   'people': {} if problems else people, 'missing_books': missing,
                   'run': {'stop': 'rejected by the audit' if problems else stop, 'steps': n, 'audit': problems or 'clean',
                           'tokens': usage, 'cost_note': 'API-equivalent; run on a subscription', 'error': err_text}},
                  open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(t, stop, f'{minutes} min', f'${usd}', 'audit:', problems or 'clean', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())

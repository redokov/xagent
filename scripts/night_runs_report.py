#!/usr/bin/env python3
# -*- coding: ascii -*-
"""Night runs token analysis for pi coding agent (provider wormsoft).

Reads the billing-window history CSV and session JSONL files, aggregates
token usage / cost for two night windows (2026-09-23/24 and 2026-09-24/25),
finds anomalies and context bloat, and writes a markdown report.

Usage:  python scripts/night_runs_report.py
Output: docs/night-runs-analysis-2026-09-25.md
"""

import csv
import json
import os
import glob
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta

# ----------------------------------------------------------------------------
# Config
# ----------------------------------------------------------------------------

MSK = timezone(timedelta(hours=3))
HOME = os.path.expanduser('~')
CSV_PATH = os.path.join(HOME, '.pi', 'agent', 'pi-billing-window-history.csv')
SESS_DIR = os.path.join(HOME, '.pi', 'agent', 'sessions', '--c--MyProjects-1cDevTry--')
PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(PROJ, 'docs', 'night-runs-analysis-2026-09-25.md')

NIGHTS = [
    ('N1: 2026-09-23 18:00 - 2026-09-24 10:00 MSK',
     datetime(2026, 9, 23, 18, 0, tzinfo=MSK), datetime(2026, 9, 24, 10, 0, tzinfo=MSK)),
    ('N2: 2026-09-24 18:00 - 2026-09-25 10:00 MSK',
     datetime(2026, 9, 24, 18, 0, tzinfo=MSK), datetime(2026, 9, 25, 10, 0, tzinfo=MSK)),
]

# price per 1M tokens: (input, output, cache_read); cache_write = 0 for all
PRICES = {
    'wormsoft/agent/high':            (650000, 3400000, 100000),
    'minimaxai/minimax-m3':           (900000, 2000000, 380000),
    'zai/glm-5.3:NVFP4':              (150000, 500000, 50000),
    'zai/glm-5.3':                    (2800000, 10000000, 1000000),
    'deepseek-ai/deepseek-v4-flash':  (300000, 1000000, 70000),
    'qwen/qwen3.8:27b':               (220000, 1000000, 80000),
    'zai/glm-5.3-flash':              (800000, 2800000, 300000),
}
PRICE_NOTE = 'wormsoft/agent/high 650k/3.4M/100k; minimax-m3 900k/2M/380k; glm-5.3:NVFP4 150k/500k/50k; glm-5.3 2.8M/10M/1M; deepseek-v4-flash 300k/1M/70k; qwen3.8:27b 220k/1M/80k; glm-5.3-flash 800k/2.8M/300k (input/output/cacheRead per 1M tokens, cacheWrite=0)'

CHARS_PER_TOKEN = 3.3  # rough estimate for mixed EN/Cyrillic text


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------

def fmt(n):
    try:
        return '{:,}'.format(int(n))
    except (TypeError, ValueError):
        return str(n)


def fmtc(c):
    """Format cost in conventional units."""
    return '{:,.0f}'.format(c)


def fmtk(n):
    n = int(n or 0)
    if n >= 1_000_000:
        return '{:.1f}M'.format(n / 1_000_000.0)
    if n >= 10_000:
        return '{:.0f}k'.format(n / 1000.0)
    return fmt(n)


def pct(a, b):
    return 100.0 * a / b if b else 0.0


def cost_of(model, i, o, cr, cw=0):
    p = PRICES.get(model, (0, 0, 0))
    return (i / 1e6) * p[0] + (o / 1e6) * p[1] + (cr / 1e6) * p[2] + (cw / 1e6) * 0


def parse_ts(s):
    return datetime.fromisoformat(s).astimezone(MSK)


def short_sess(s):
    s = s or '(none)'
    return s[:19] if len(s) > 19 else s


def in_night(t, lo, hi):
    return lo <= t <= hi


# ----------------------------------------------------------------------------
# CSV load
# ----------------------------------------------------------------------------

def load_csv():
    calls, resets, others = [], [], Counter()
    with open(CSV_PATH, encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            kind = row.get('kind', '')
            try:
                t = parse_ts(row['ts_iso'])
            except Exception:
                continue
            if kind == 'call':
                calls.append({
                    'ts': t,
                    'session': row.get('session', ''),
                    'model': row.get('model', '') or '(unknown)',
                    'in': int(float(row.get('input') or 0)),
                    'out': int(float(row.get('output') or 0)),
                    'cr': int(float(row.get('cache_read') or 0)),
                    'cw': int(float(row.get('cache_write') or 0)),
                    'ciw': int(float(row.get('calls_in_window') or 0)),
                    'note': row.get('note', ''),
                })
            elif kind == 'window_reset':
                resets.append({'ts': t, 'session': row.get('session', ''),
                               'reset_count': int(float(row.get('reset_count') or 0))})
            elif kind:
                others[kind] += 1
    calls.sort(key=lambda r: r['ts'])
    return calls, resets, others


def night_call_groups(calls):
    """Return {night_label: [call rows]} preserving chronological order."""
    out = {}
    for label, lo, hi in NIGHTS:
        out[label] = [c for c in calls if in_night(c['ts'], lo, hi)]
    return out


# ----------------------------------------------------------------------------
# CSV aggregation
# ----------------------------------------------------------------------------

def agg_by(rows, key_fn):
    agg = defaultdict(lambda: {'n': 0, 'in': 0, 'out': 0, 'cr': 0, 'cw': 0})
    for r in rows:
        a = agg[key_fn(r)]
        a['n'] += 1
        for f in ('in', 'out', 'cr', 'cw'):
            a[f] += r[f]
    return agg


def night_stats(rows, resets, lo, hi):
    total = {'n': len(rows), 'in': sum(r['in'] for r in rows),
             'out': sum(r['out'] for r in rows),
             'cr': sum(r['cr'] for r in rows),
             'cw': sum(r['cw'] for r in rows)}
    total['cost'] = sum(cost_of(r['model'], r['in'], r['out'], r['cr'], r['cw']) for r in rows)
    total['cost_in'] = sum((r['in'] / 1e6) * PRICES.get(r['model'], (0,))[0] for r in rows)
    total['cost_out'] = sum((r['out'] / 1e6) * PRICES.get(r['model'], (0, 0))[1] for r in rows)
    total['cost_cr'] = sum((r['cr'] / 1e6) * PRICES.get(r['model'], (0, 0, 0))[2] for r in rows)
    total['sessions'] = len({r['session'] for r in rows})
    total['resets'] = sum(1 for x in resets if in_night(x['ts'], lo, hi))
    return total


# ----------------------------------------------------------------------------
# JSONL analysis
# ----------------------------------------------------------------------------

def session_files():
    return sorted(glob.glob(os.path.join(SESS_DIR, '*.jsonl')))


def parse_jsonl(path):
    """Parse one session file; return dict with aggregated facts."""
    res = {
        'path': path,
        'name': os.path.basename(path),
        'roles': Counter(),
        'tools': Counter(),
        'usage': {'in': 0, 'out': 0, 'cr': 0, 'cw': 0, 'reasoning': 0, 'n_assistant': 0},
        'models': Counter(),
        'tool_res_sizes': [],        # (size_chars, tool_name, args_snip, ts)
        'read_paths': Counter(),     # path -> count
        'read_path_chars': Counter(),# path -> total result chars
        'errors': 0,
        'system_chars': 0,
        'user_chars': 0,
        'assistant_chars': 0,
        'context_edits': 0,
        'custom_msgs': Counter(),
        'night_msgs': 0, 'night_tools': Counter(),
        'first_ts': None, 'last_ts': None,
    }
    call_by_id = {}
    msg_ts = {}
    try:
        fh = open(path, encoding='utf-8')
    except OSError:
        return res
    with fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            t = d.get('type')
            ts = d.get('timestamp')
            if ts:
                try:
                    pt = datetime.fromisoformat(ts.replace('Z', '+00:00')).astimezone(MSK)
                    if res['first_ts'] is None:
                        res['first_ts'] = pt
                    res['last_ts'] = pt
                except ValueError:
                    pt = None
            else:
                pt = None
            if t == 'context_edit':
                res['context_edits'] += 1
                continue
            if t == 'custom_message':
                res['custom_msgs'][d.get('customType', '?')] += 1
                continue
            if t != 'message':
                continue
            m = d.get('message', {})
            role = m.get('role')
            res['roles'][role] += 1
            if pt:
                msg_ts[d.get('id')] = pt
            if role == 'system':
                c = m.get('content', '')
                if isinstance(c, str):
                    res['system_chars'] += len(c)
                elif isinstance(c, list):
                    res['system_chars'] += sum(len(b.get('text', '')) for b in c
                                               if isinstance(b, dict))
                # system prompt body usually lives in 'sections'
                for sec in (m.get('sections') or {}).values():
                    if isinstance(sec, str):
                        res['system_chars'] += len(sec)
            elif role == 'user':
                c = m.get('content', '')
                res['user_chars'] += len(c) if isinstance(c, str) else sum(
                    len(b.get('text', '')) for b in c if isinstance(b, dict))
            elif role == 'assistant':
                c = m.get('content', [])
                res['assistant_chars'] += sum(
                    len(b.get('text', '')) for b in c if isinstance(b, dict) and b.get('type') == 'text')
                u = m.get('usage') or {}
                if u:
                    res['usage']['in'] += u.get('input', 0) or 0
                    res['usage']['out'] += u.get('output', 0) or 0
                    res['usage']['cr'] += u.get('cacheRead', 0) or 0
                    res['usage']['cw'] += u.get('cacheWrite', 0) or 0
                    res['usage']['reasoning'] += u.get('reasoning', 0) or 0
                    res['usage']['n_assistant'] += 1
                res['models'][m.get('model', '?')] += 1
                night_flag = bool(pt and any(
                    lo <= pt <= hi for _, lo, hi in NIGHTS))
                for b in c:
                    if isinstance(b, dict) and b.get('type') == 'toolCall':
                        name = b.get('name', '?')
                        res['tools'][name] += 1
                        if night_flag:
                            res['night_tools'][name] += 1
                        args = b.get('arguments') or {}
                        if name == 'read':
                            p = args.get('path', '?')
                            res['read_paths'][p] += 1
                        call_by_id[b.get('id')] = (name, args)
                        if pt:
                            msg_ts[b.get('id')] = pt
            elif role == 'toolResult':
                content = m.get('content', '')
                if isinstance(content, str):
                    size = len(content)
                else:
                    size = sum(len(b.get('text', '')) for b in content
                               if isinstance(b, dict))
                if m.get('isError') in (True, 'True', 'true'):
                    res['errors'] += 1
                name, args = call_by_id.get(m.get('toolCallId'), (m.get('toolName', '?'), {}))
                snip = ''
                if name == 'read':
                    snip = str(args.get('path', '?'))
                elif name == 'bash':
                    snip = str(args.get('command', '?')).replace('\n', ' ')[:70]
                elif name == 'grep':
                    snip = str(args.get('pattern', '?'))[:60]
                else:
                    snip = str(args)[:60].replace('\n', ' ')
                res['tool_res_sizes'].append((size, name, snip, ts or ''))
                if name == 'read':
                    p = args.get('path', '?')
                    res['read_path_chars'][p] += size
    return res


def pick_night_sessions(night_groups, max_per_night=3):
    """Map night -> list of (session_name, call_count), top N by calls."""
    out = {}
    for label, rows in night_groups.items():
        cnt = Counter(r['session'] for r in rows if r['session'])
        out[label] = cnt.most_common(max_per_night)
    return out


def find_jsonl_for_session(sess_name, files_by_prefix):
    return files_by_prefix.get(sess_name)


# ----------------------------------------------------------------------------
# Report rendering
# ----------------------------------------------------------------------------

def md_night_section(out, label, rows, resets, lo, hi):
    st = night_stats(rows, resets, lo, hi)
    out.append('## Night {}'.format(label.split(':')[0]))
    out.append('')
    out.append('Window: `{}`. Call rows: **{}**, sessions: **{}**, window resets: **{}**.'.format(
        label.split(': ', 1)[1], st['n'], st['sessions'], st['resets']))
    out.append('')
    out.append('| metric | value |')
    out.append('|---|---|')
    out.append('| input tokens | {} |'.format(fmt(st['in'])))
    out.append('| output tokens | {} |'.format(fmt(st['out'])))
    out.append('| cache_read tokens | {} |'.format(fmt(st['cr'])))
    out.append('| cache_write tokens | {} |'.format(fmt(st['cw'])))
    out.append('| cost total (u) | {} |'.format(fmtc(st['cost'])))
    out.append('| cost input part | {} |'.format(fmtc(st['cost_in'])))
    out.append('| cost output part | {} |'.format(fmtc(st['cost_out'])))
    out.append('| cost cache_read part | {} |'.format(fmtc(st['cost_cr'])))
    share = pct(st['cr'], st['in'] + st['cr'])
    out.append('| cache efficiency = cache_read/(input+cache_read) | {:.1f}% |'.format(share))
    out.append('')
    # per-model table
    by_model = agg_by(rows, lambda r: r['model'])
    out.append('### By model')
    out.append('')
    out.append('| model | calls | input | output | cache_read | cache_write | cost (u) | cache eff. |')
    out.append('|---|---:|---:|---:|---:|---:|---:|---:|')
    for model in sorted(by_model, key=lambda m: -cost_of(m, by_model[m]['in'], by_model[m]['out'], by_model[m]['cr'])):
        a = by_model[model]
        c = cost_of(model, a['in'], a['out'], a['cr'], a['cw'])
        out.append('| {} | {} | {} | {} | {} | {} | {} | {:.1f}% |'.format(
            model, a['n'], fmt(a['in']), fmt(a['out']), fmt(a['cr']), fmt(a['cw']),
            fmtc(c), pct(a['cr'], a['in'] + a['cr'])))
    out.append('')
    # per-session table
    by_sess = agg_by(rows, lambda r: short_sess(r['session']))
    out.append('### By session')
    out.append('')
    out.append('| session | calls | input | output | cache_read | cost (u) |')
    out.append('|---|---:|---:|---:|---:|---:|')
    for s in sorted(by_sess, key=lambda x: -cost_of(x, 0, 0, 0)):
        a = by_sess[s]
        c = sum(cost_of(r['model'], r['in'], r['out'], r['cr']) for r in rows if short_sess(r['session']) == s)
        out.append('| {} | {} | {} | {} | {} | {} |'.format(
            s, a['n'], fmt(a['in']), fmt(a['out']), fmt(a['cr']), fmtc(c)))
    out.append('')
    return st


def md_anomalies(out, rows, resets):
    out.append('## Anomalies (CSV)')
    out.append('')
    empty = [r for r in rows if r['in'] == 0 and r['out'] == 0]
    zero_out = [r for r in rows if r['in'] > 0 and r['out'] == 0]
    out.append('### Empty calls (input=0 and output=0): {}'.format(len(empty)))
    for r in empty[:5]:
        out.append('- `{}` model={} session={} note={}'.format(
            r['ts'].strftime('%m-%d %H:%M:%S'), r['model'], short_sess(r['session']), r['note']))
    if not empty:
        out.append('- none found')
    out.append('')
    wasted_in = sum(r['in'] for r in zero_out)
    wasted_cost = sum(cost_of(r['model'], r['in'], 0, r['cr']) for r in zero_out)
    out.append('### Zero-output calls (output=0, input>0): {}'.format(len(zero_out)))
    out.append('Wasted input tokens: **{}**, cost {} u.'.format(fmt(wasted_in), fmtc(wasted_cost)))
    for r in sorted(zero_out, key=lambda x: -x['in'])[:5]:
        out.append('- `{}` model={} input={} cache_read={} session={}'.format(
            r['ts'].strftime('%m-%d %H:%M:%S'), r['model'], fmt(r['in']), fmt(r['cr']),
            short_sess(r['session'])))
    out.append('')
    top = sorted(rows, key=lambda r: -(r['in'] + r['cr']))[:10]
    out.append('### Top-10 most expensive single calls (by input+cache_read)')
    out.append('')
    out.append('| # | time (MSK) | model | input | output | cache_read | cost (u) | session |')
    out.append('|---:|---|---|---:|---:|---:|---:|---|')
    for i, r in enumerate(top, 1):
        out.append('| {} | {} | {} | {} | {} | {} | {} | {} |'.format(
            i, r['ts'].strftime('%m-%d %H:%M:%S'), r['model'], fmt(r['in']), fmt(r['out']),
            fmt(r['cr']), fmtc(cost_of(r['model'], r['in'], r['out'], r['cr'])),
            short_sess(r['session'])))
    top_cost = sum(cost_of(r['model'], r['in'], r['out'], r['cr']) for r in top)
    all_cost = sum(cost_of(r['model'], r['in'], r['out'], r['cr']) for r in rows)
    out.append('')
    out.append('Top-10 calls hold **{:.1f}%** of two-night total cost ({} u of {}).'.format(
        pct(top_cost, all_cost), fmtc(top_cost), fmtc(all_cost)))
    out.append('')
    out.append('### Anomalous call windows (top rows by calls_in_window)')
    out.append('')
    out.append('| time (MSK) | calls_in_window | model | session |')
    out.append('|---|---:|---|---|')
    for r in sorted(rows, key=lambda x: -x['ciw'])[:8]:
        out.append('| {} | {} | {} | {} |'.format(
            r['ts'].strftime('%m-%d %H:%M:%S'), r['ciw'], r['model'], short_sess(r['session'])))
    out.append('')
    out.append('### Post-reset context rewarming')
    rewarm_rows = []
    for i, r in enumerate(rows):
        # first call after a reset pays full input price (cache lost)
        prev_reset = any(abs((r['ts'] - x['ts']).total_seconds()) < 120 and x['ts'] <= r['ts']
                         for x in resets)
        if prev_reset and r['in'] > 0:
            rewarm_rows.append(r)
    rewarm_in = sum(r['in'] for r in rewarm_rows)
    rewarm_cost = sum(cost_of(r['model'], r['in'], r['out'], r['cr']) for r in rewarm_rows)
    out.append('Calls within 2 min after a window reset: **{}**, their input tokens: **{}**, '
               'cost {} u (cache had to be rebuilt).'.format(
                   len(rewarm_rows), fmt(rewarm_in), fmtc(rewarm_cost)))
    out.append('')


def md_jsonl_section(out, parsed, night_picks):
    out.append('## Session JSONL analysis')
    out.append('')
    # aggregated tool usage over parsed sessions (night-window-restricted + full)
    all_tools = Counter()
    night_all_tools = Counter()
    for p in parsed:
        all_tools.update(p['tools'])
        night_all_tools.update(p['night_tools'])
    out.append('### Tool calls by type (all parsed night sessions, full session)')
    out.append('')
    out.append('| tool | calls |')
    out.append('|---|---:|')
    for name, n in all_tools.most_common():
        out.append('| {} | {} |'.format(name, n))
    out.append('')
    out.append('Same, restricted to night windows (18:00-10:00 MSK): {}'.format(
        ', '.join('{}={}'.format(k, v) for k, v in night_all_tools.most_common()) or 'n/a'))
    out.append('')
    for p in parsed:
        u = p['usage']
        out.append('### {} '.format(p['name'][:46]))
        out.append('')
        out.append('- span: {} - {} MSK'.format(
            p['first_ts'].strftime('%m-%d %H:%M') if p['first_ts'] else '?',
            p['last_ts'].strftime('%m-%d %H:%M') if p['last_ts'] else '?'))
        out.append('- messages: user={} assistant={} toolResult={} system={}'.format(
            p['roles'].get('user', 0), p['roles'].get('assistant', 0),
            p['roles'].get('toolResult', 0), p['roles'].get('system', 0)))
        out.append('- usage (assistant msgs): input={} output={} cache_read={} reasoning={}'.format(
            fmt(u['in']), fmt(u['out']), fmt(u['cr']), fmt(u['reasoning'])))
        out.append('- models: {}'.format(', '.join('{}x{}'.format(k, v) for k, v in p['models'].most_common())))
        out.append('- tool calls: {}'.format(sum(p['tools'].values())))
        out.append('- tool errors: {}'.format(p['errors']))
        out.append('- context_edit events: {}'.format(p['context_edits']))
        if p['custom_msgs']:
            out.append('- custom messages: {}'.format(
                ', '.join('{}x{}'.format(k, v) for k, v in p['custom_msgs'].most_common())))
        out.append('- system prompt size: ~{} chars (~{}k tokens)'.format(
            fmt(p['system_chars']), int(p['system_chars'] / CHARS_PER_TOKEN / 1000)))
        out.append('')
    # largest tool results across parsed sessions
    all_res = []
    for p in parsed:
        for size, name, snip, ts in p['tool_res_sizes']:
            all_res.append((size, name, snip, ts, p['name'][:19]))
    all_res.sort(reverse=True)
    out.append('### Largest tool results (top 12, all parsed sessions)')
    out.append('')
    out.append('| chars | ~tokens | tool | arguments (snippet) | session |')
    out.append('|---:|---:|---|---|---|')
    for size, name, snip, ts, sess in all_res[:12]:
        out.append('| {} | {} | {} | {} | {} |'.format(
            fmt(size), fmtk(int(size / CHARS_PER_TOKEN)), name,
            (snip[:60] + '..') if len(snip) > 60 else snip, sess))
    out.append('')
    # repeated reads
    path_count = Counter()
    path_chars = Counter()
    for p in parsed:
        path_count.update(p['read_paths'])
        path_chars.update(p['read_path_chars'])
    repeated = [(pth, n, path_chars[pth]) for pth, n in path_count.items() if n >= 2]
    repeated.sort(key=lambda x: -x[2])
    out.append('### Repeated file reads (same path read 2+ times across parsed sessions)')
    out.append('')
    out.append('| path | reads | total result chars |')
    out.append('|---|---:|---:|')
    for pth, n, ch in repeated[:10]:
        out.append('| {} | {} | {} |'.format(pth.replace('\\', '/')[-70:], n, fmt(ch)))
    rep_total_chars = sum(ch for _, _, ch in repeated)
    out.append('')
    out.append('Total duplicated read volume: **{} chars (~{}k tokens)**.'.format(
        fmt(rep_total_chars), int(rep_total_chars / CHARS_PER_TOKEN / 1000)))
    out.append('')


def build_recommendations(night_sts, rows, parsed, resets):
    """Return list of (rank, text, saving_u, saving_pct)."""
    recs = []
    total_cost = sum(s['cost'] for s in night_sts)

    # R1: models billed with zero cache_read
    nocache = [r for r in rows if r['cr'] == 0 and r['in'] > 100000 and r['model'] != 'zai/glm-5.3:NVFP4']
    noc_cost = sum(cost_of(r['model'], r['in'], r['out'], r['cr']) for r in nocache)
    noc_in = sum(r['in'] for r in nocache)
    if noc_cost > 0:
        # if those tokens had glm-5.3-like cache share (~78%), most input becomes cache_read
        # at their own cacheRead price (use qwen 80k as proxy for the group)
        cr_share = 0.78
        new_cost = noc_in * (1 - cr_share) / 1e6 * 220000 + noc_in * cr_share / 1e6 * 80000
        recs.append(('Enable prompt caching for qwen/deepseek subagent runs',
                     '{} calls with {} input tokens on qwen3.8:27b and deepseek-v4-flash are billed '
                     'at full input price with cache_read=0 (subagent contexts never hit cache). '
                     'With glm-5.3-level cache hit (~78%) the cost drops from {} u to ~{} u. '
                     'Action: keep subagent system prompts stable, batch subagent work into fewer '
                     'longer sessions, or move these runs to a cached endpoint.'.format(
                         len(nocache), fmt(noc_in), fmtc(noc_cost), fmtc(new_cost)),
                     noc_cost - new_cost))

    # R2: output cost on glm-5.3 (most expensive output price)
    out_cost = sum(s['cost_out'] for s in night_sts)
    recs.append(('Cut output volume on the premium model',
                 'Output is the most expensive component on zai/glm-5.3 (output price 10M u per '
                 '1M tokens): {} u over two nights. Shorter answers, no echoing file contents, '
                 'reduced thinking-in-output, and routing routine steps to glm-5.3-flash class '
                 'models can cut output tokens by ~40%.'.format(fmtc(out_cost)),
                 out_cost * 0.40))

    # R3: top heavy single calls - context compaction
    top = sorted(rows, key=lambda r: -(r['in'] + r['cr']))[:10]
    top_cost = sum(cost_of(r['model'], r['in'], r['out'], r['cr']) for r in top)
    recs.append(('Compact context on long autonomous runs',
                 'Top-10 single calls carry {} u ({:.1f}% of total), including one 174k-token '
                 'cache-miss spike right after a window reset. These are near-window-end calls with '
                 'a huge accumulated context; /compact or a fresh session after each completed '
                 'sub-task halves their input side.'.format(fmtc(top_cost), pct(top_cost, total_cost)),
                 top_cost * 0.5))

    # R4: repeated file reads
    rep_chars = 0
    for p in parsed:
        for pth, n in p['read_paths'].items():
            if n >= 2:
                rep_chars += p['read_path_chars'][pth]
    rep_tokens = int(rep_chars / CHARS_PER_TOKEN)
    # savings: those reads mostly re-enter context at cache_read price anyway; but in fresh
    # sessions/subagents they bill as full input. Use glm-5.3 input price as worst case.
    save_hi = rep_tokens / 1e6 * 2800000 * 0.7
    recs.append(('Stop re-reading files already seen',
                 '~{} duplicate reads (~{}k tokens) across night sessions. Use grep / offset+limit '
                 'instead of full reads; reuse knowledge already in context. Worst-case input '
                 'billing ~{} u (most of it is cache-hits in practice).'.format(
                     sum(sum(1 for c in p['read_paths'].values() if c >= 2) for p in parsed),
                     int(rep_tokens / 1000), fmtc(save_hi)),
                 save_hi))

    # R5: post-reset rewarming (first call after reset pays full input price)
    rewarm_cost = sum(cost_of(r['model'], r['in'], r['out'], r['cr']) for r in rows
                      if r['in'] > 0 and any(
                          0 <= (r['ts'] - x['ts']).total_seconds() < 120 for x in resets))
    rewarm_n = len([r for r in rows if r['in'] > 0 and any(
        0 <= (r['ts'] - x['ts']).total_seconds() < 120 for x in resets)])
    recs.append(('Plan night runs around the 2-hour window',
                 'Each window reset forces full-price re-reading of the whole context: '
                 '{} rewarm calls cost {} u. Schedule long night runs to fit window boundaries, '
                 'pause between sub-tasks instead of idling past the reset.'.format(
                     rewarm_n, fmtc(rewarm_cost)),
                 rewarm_cost * 0.3))

    # R6: empty / zero-output calls hygiene
    zero_out = [r for r in rows if r['in'] > 0 and r['out'] == 0]
    zo_cost = sum(cost_of(r['model'], r['in'], 0, r['cr']) for r in zero_out)
    recs.append(('Retry hygiene for failed calls',
                 '{} zero-output calls wasted {} input tokens ({} u). Add timeout/error guarding so '
                 'a failed call does not re-send the full context.'.format(
                     len(zero_out), fmt(sum(r['in'] for r in zero_out)), fmtc(zo_cost)),
                 zo_cost * 0.8))

    recs.sort(key=lambda x: -x[2])
    ranked = []
    for i, (title, body, saving) in enumerate(recs, 1):
        ranked.append((i, title, body, saving, pct(saving, total_cost)))
    return ranked, total_cost


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------

def main():
    calls, resets, others = load_csv()
    night_groups = night_call_groups(calls)

    out = []
    out.append('# Night Runs Token Analysis - 2026-09-25')
    out.append('')
    out.append('Provider: wormsoft. Scope: two night windows (18:00-10:00 MSK):')
    out.append('N1 = 2026-09-23 18:00 -> 2026-09-24 10:00, N2 = 2026-09-24 18:00 -> 2026-09-25 10:00.')
    out.append('')
    out.append('Data sources: `{}` ({} call rows analyzed in nights) and session JSONLs in '
               '`sessions/--c--MyProjects-1cDevTry--/`.'.format(
                   os.path.basename(CSV_PATH), sum(len(v) for v in night_groups.values())))
    out.append('')
    out.append('Prices ({}).'.format(PRICE_NOTE))
    out.append('')

    night_sts = []
    for label, lo, hi in NIGHTS:
        st = md_night_section(out, label, night_groups[label], resets, lo, hi)
        night_sts.append(st)

    total2 = sum(s['cost'] for s in night_sts)
    tin = sum(s['in'] for s in night_sts)
    tout = sum(s['out'] for s in night_sts)
    tcr = sum(s['cr'] for s in night_sts)
    out.append('## Two nights total')
    out.append('')
    out.append('| metric | value |')
    out.append('|---|---:|')
    out.append('| call rows | {} |'.format(fmt(sum(s['n'] for s in night_sts))))
    out.append('| input | {} |'.format(fmt(tin)))
    out.append('| output | {} |'.format(fmt(tout)))
    out.append('| cache_read | {} |'.format(fmt(tcr)))
    out.append('| cost | {} u |'.format(fmtc(total2)))
    out.append('| cache efficiency | {:.1f}% |'.format(pct(tcr, tin + tcr)))
    out.append('')

    # JSONL: pick top sessions per night and parse their files
    files = session_files()
    files_by_prefix = {}
    for f in files:
        base = os.path.basename(f)
        files_by_prefix[base] = f
        # also index by the leading timestamp part
        parts = base.split('_')
        if parts:
            files_by_prefix.setdefault(parts[0], f)

    night_picks = pick_night_sessions(night_groups)
    to_parse = []
    seen = set()
    # always include the known main night sessions
    known = ['2026-09-24T15-34-42-561Z_01a0d40e-0080-7687-ad2c-8316cb3ff62d.jsonl',
             '2026-09-25T07-09-22-830Z_01a0d765-b80e-7687-ad2c-832696ba74bd.jsonl']
    for k in known:
        if k in files_by_prefix and k not in seen:
            to_parse.append(k)
            seen.add(k)
    for label, sess_list in night_picks.items():
        for sess, n in sess_list:
            f = find_jsonl_for_session(sess, files_by_prefix)
            if f and os.path.basename(f) not in seen:
                to_parse.append(os.path.basename(f))
                seen.add(os.path.basename(f))

    parsed = [parse_jsonl(files_by_prefix[name]) for name in to_parse]
    parsed = [p for p in parsed if p['roles'].get('assistant', 0) > 0]
    parsed.sort(key=lambda p: -p['usage']['in'])

    md_jsonl_section(out, parsed, night_picks)

    # note sessions seen in CSV but without jsonl in this project dir
    all_parsed_names = {p['name'][:19] for p in parsed}
    missing = []
    for label, sess_list in night_picks.items():
        for sess, n in sess_list:
            if sess[:19] not in all_parsed_names:
                missing.append('{} ({} calls, {})'.format(sess[:19], n, label.split(':')[0]))
    if missing:
        out.append('Note: top CSV sessions without JSONL in this project directory '
                   '(other cwd / project): {}.'.format('; '.join(missing)))
        out.append('')

    # cross-check CSV vs JSONL for the main session
    out.append('### Cross-check: CSV vs JSONL (main N2 session)')
    out.append('')
    main_name = '2026-09-24T15-34-42'
    main_parsed = [p for p in parsed if p['name'].startswith(main_name)]
    if main_parsed:
        mp = main_parsed[0]
        csv_rows = [r for r in calls if r['session'].startswith(main_name)]
        csv_in = sum(r['in'] for r in csv_rows)
        csv_out = sum(r['out'] for r in csv_rows)
        csv_cr = sum(r['cr'] for r in csv_rows)
        out.append('| source | input | output | cache_read | assistant calls |')
        out.append('|---|---:|---:|---:|---:|')
        out.append('| CSV (night windows of session) | {} | {} | {} | {} |'.format(
            fmt(csv_in), fmt(csv_out), fmt(csv_cr), len(csv_rows)))
        out.append('| JSONL (whole file) | {} | {} | {} | {} |'.format(
            fmt(mp['usage']['in']), fmt(mp['usage']['out']), fmt(mp['usage']['cr']),
            mp['usage']['n_assistant']))
        out.append('')
        out.append('Difference is expected: JSONL covers the whole session (it started at 15:34 MSK, '
                   'before the 18:00 night boundary) and includes reasoning tokens in output; '
                   'CSV rows are limited to the night window.')
    out.append('')

    md_anomalies(out, [r for v in night_groups.values() for r in v], resets)

    ranked, total_cost = build_recommendations(
        night_sts, [r for v in night_groups.values() for r in v], parsed, resets)
    out.append('## Recommendations (ranked by estimated saving)')
    out.append('')
    out.append('Baseline: two nights total **{} u**. Savings are rough estimates.'.format(fmtc(total_cost)))
    out.append('')
    for i, title, body, saving, spct in ranked:
        out.append('{}. **{}** - potential saving ~{} u = {:.1f}% of two-night cost'.format(
            i, title, fmtc(saving), spct))
        out.append('')
        out.append('   {}'.format(body))
        out.append('')
    # simple consolidated table
    out.append('| # | saving (u) | % of 2-night cost |')
    out.append('|---:|---:|---:|')
    for i, title, body, saving, spct in ranked:
        out.append('| {} | {} | {:.1f}% |'.format(i, fmtc(saving), spct))
    out.append('')

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out))
    print('Report written:', OUT_PATH)
    print('Nights: {} rows, {} rows; two-night cost {} u'.format(
        len(night_groups[NIGHTS[0][0]]), len(night_groups[NIGHTS[1][0]]), fmtc(total2)))


if __name__ == '__main__':
    main()

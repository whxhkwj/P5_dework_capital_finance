# -*- coding: utf-8 -*-
"""运行 A/B/C 全网格，写出 outputs/{A,B,C}_grid.csv。失败/不可行/崩溃点全部保留。"""
import csv
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
from grids import CSV_COLUMNS, grid_rows  # noqa: E402

OUT_DIR = os.path.join(BASE, 'outputs')
LOG_DIR = os.path.join(BASE, 'logs')
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

LOG = os.path.join(LOG_DIR, 'run.log')


def log(msg):
    line = '%s | %s' % (time.strftime('%Y-%m-%d %H:%M:%S'), msg)
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def main():
    if os.path.exists(LOG):
        os.remove(LOG)
    t0 = time.time()
    buckets = {'A': [], 'B': [], 'C': []}
    n = 0
    for row in grid_rows():
        buckets[row['route']].append(row)
        n += 1
    log('grid expanded: %d rows (A=%d B=%d C=%d)' % (
        n, len(buckets['A']), len(buckets['B']), len(buckets['C'])))

    for route, fname in [('A', 'A_grid.csv'), ('B', 'B_grid.csv'),
                         ('C', 'C_grid.csv')]:
        path = os.path.join(OUT_DIR, fname)
        with open(path, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
            w.writeheader()
            for row in buckets[route]:
                w.writerow(row)
        n_pass = sum(1 for r in buckets[route] if r['phase2_success'])
        log('%s -> %s: %d rows, phase2_success=%d' % (
            route, fname, len(buckets[route]), n_pass))

    # 账本硬条件自检：每一行 ledger_gap_max 必须 <= 1e-8（崩溃行除外）
    bad = []
    for route, rows in buckets.items():
        for r in rows:
            if r['error'] == '' and not r['ledger_ok']:
                bad.append((route, r['gA'], r['tau_K'], r['theta'],
                            r['ledger_gap_max']))
    if bad:
        log('LEDGER FAILURES: %d' % len(bad))
        for b in bad[:20]:
            log('  ' + str(b))
    else:
        log('ledger check: all feasible runs ledger_gap_max <= 1e-8')

    summary = {
        'total_rows': n,
        'A_rows': len(buckets['A']), 'B_rows': len(buckets['B']),
        'C_rows': len(buckets['C']),
        'A_pass': sum(1 for r in buckets['A'] if r['phase2_success']),
        'B_pass': sum(1 for r in buckets['B'] if r['phase2_success']),
        'C_pass': sum(1 for r in buckets['C'] if r['phase2_success']),
        'elapsed_sec': round(time.time() - t0, 3),
    }
    with open(os.path.join(OUT_DIR, '_run_summary.json'), 'w',
              encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    log('done: %s' % json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()

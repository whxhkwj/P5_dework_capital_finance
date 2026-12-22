# -*- coding: utf-8 -*-
"""干净复跑入口：清理旧产物 -> 全网格 -> 汇总/图 -> 报告/参数 -> SHA256。"""
import csv  # noqa: F401
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)

STEPS = [
    ['python3', os.path.join(HERE, 'run_grids.py')],
    ['python3', os.path.join(HERE, 'summarize.py')],
    ['python3', os.path.join(HERE, 'make_report.py')],
]

# 参与哈希的产物（相对 BASE）
HASH_FILES = []
for d in ['scripts', 'outputs', 'figs']:
    for root, _, names in os.walk(os.path.join(BASE, d)):
        for n in sorted(names):
            if n.endswith('.pyc'):
                continue
            p = os.path.join(root, n)
            HASH_FILES.append(os.path.relpath(p, BASE))
HASH_FILES += ['report.md', 'params.json', 'logs/run.log']


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    # 清理旧产物（保留引擎副本与 scripts）
    for d in ['outputs', 'figs', 'logs']:
        p = os.path.join(BASE, d)
        if os.path.isdir(p):
            shutil.rmtree(p)
        os.makedirs(p, exist_ok=True)
    for f in ['report.md', 'params.json', 'SHA256SUMS.txt']:
        p = os.path.join(BASE, f)
        if os.path.exists(p):
            os.remove(p)

    for cmd in STEPS:
        print('$', ' '.join(cmd), flush=True)
        subprocess.run(cmd, check=True, cwd=BASE)

    # 生成哈希
    lines = []
    for rel in sorted(HASH_FILES):
        p = os.path.join(BASE, rel)
        if os.path.exists(p):
            lines.append('%s  %s' % (sha256(p), rel))
    with open(os.path.join(BASE, 'SHA256SUMS.txt'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(lines) + '\n')

    print('RUN ALL DONE; %d hashed artifacts' % len(lines))


if __name__ == '__main__':
    main()

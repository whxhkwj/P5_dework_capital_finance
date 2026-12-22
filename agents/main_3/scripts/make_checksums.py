# -*- coding: utf-8 -*-
"""生成 SHA256SUMS.txt：脚本、CSV、图、日志、params.json、report.md。"""
import os
import hashlib
import glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    patterns = [
        'scripts/*.py',
        'outputs/*.csv',
        'outputs/_stats.json',
        'figs/*.png',
        'logs/run.log',
        'params.json',
        'report.md',
    ]
    files = []
    for pat in patterns:
        files.extend(sorted(glob.glob(os.path.join(ROOT, pat))))
    lines = []
    for p in sorted(files):
        rel = os.path.relpath(p, ROOT)
        lines.append(f'{sha256(p)}  {rel}')
    out = os.path.join(ROOT, 'SHA256SUMS.txt')
    with open(out, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'SHA256SUMS.txt written: {len(lines)} files -> {out}')


if __name__ == '__main__':
    main()

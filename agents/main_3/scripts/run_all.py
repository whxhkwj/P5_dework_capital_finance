# -*- coding: utf-8 -*-
"""
P5 main_3 一键复跑入口：先跑全网格 (run_grid.py)，再出汇总/图/报告参数 (make_outputs.py)。
用法：python3 scripts/run_all.py
所有产物落在 agents/main_3/{outputs,figs,logs}、params.json、report.md。
"""
import os
import sys
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import run_grid      # noqa: E402
import make_outputs  # noqa: E402
import make_checksums  # noqa: E402

if __name__ == '__main__':
    print('== [1/3] full grid A/B/C ==')
    run_grid.main()
    print('== [2/3] summaries, figures, params.json ==')
    make_outputs.main()
    print('== [3/3] SHA256SUMS.txt ==')
    make_checksums.main()
    print('== DONE. Outputs under', ROOT)

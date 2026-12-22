#!/usr/bin/env bash
# p2_global 复跑脚本：模型网格 -> 图表 -> 校验和
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/run_global_model.py
python3 scripts/make_figures.py
python3 scripts/make_checksums.py
echo "done. verify: sha256sum -c SHA256SUMS.txt"

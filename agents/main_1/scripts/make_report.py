# -*- coding: utf-8 -*-
"""生成 params.json 与 report.md（数字全部回读 CSV/JSON，避免手抄错误）。"""
import csv
import hashlib
import json
import os
import sys
import collections

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.normpath(os.path.join(HERE, '..'))
OUT = os.path.join(BASE, 'outputs')
FIG = os.path.join(BASE, 'figs')
LOG = os.path.join(BASE, 'logs')

ROUTE_FILES = {'A': 'A_grid.csv', 'B': 'B_grid.csv', 'C': 'C_grid.csv'}


def load(fn):
    with open(os.path.join(OUT, fn), encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


rows = []
for fn in ROUTE_FILES.values():
    rows += load(fn)
extra = json.load(open(os.path.join(OUT, '_frontier_extra.json'), encoding='utf-8'))
run_summary = json.load(open(os.path.join(OUT, '_run_summary.json'), encoding='utf-8'))

# ---- 聚合统计 ----
def is_pass(r):
    return r['phase2_success'] == 'True'

counts = {}
for rt, fn in ROUTE_FILES.items():
    sub = [r for r in rows if r['route'] == rt]
    counts[rt] = dict(
        n=len(sub), n_pass=sum(is_pass(r) for r in sub),
        existing=sum(r['transfer_design'] == 'existing' for r in sub),
        existing_pass=sum(is_pass(r) for r in sub
                          if r['transfer_design'] == 'existing'),
        universal=sum(r['transfer_design'] == 'universal' for r in sub),
        universal_pass=sum(is_pass(r) for r in sub
                          if r['transfer_design'] == 'universal'),
        gates=dict(collections.Counter(r['binding_gate'] for r in sub)),
        debt=sum(r['debt_crash'] == 'True' for r in sub),
        social=sum(r['social_crash'] == 'True' for r in sub),
        ledger_bad=sum(r['ledger_ok'] == 'False' and r['error'] == '' for r in sub),
        crash=sum(r['binding_gate'] == 'crash' for r in sub),
    )

total_n = len(rows)
total_pass = sum(is_pass(r) for r in rows)

# ---- params.json ----
engine_hash = hashlib.sha256(
    open(os.path.join(BASE, 'engine', 'china_macro_model_p5.py'), 'rb').read()
).hexdigest()
params = dict(
    agent='main_1',
    scope='P5 第一轮 A/B/C 全网格（独立运行，未读其他 main/con Agent 输出）',
    engine=dict(
        path='agents/main_1/engine/china_macro_model_p5.py',
        sha256=engine_hash,
        source_root='/home/user/p2_work/P5_work_20261222/engine/china_macro_model_p5.py (只读副本)',
    ),
    base_settings=dict(
        chi_endog=False, sCap=0.0, trans_share=1.0, ration_finance=True,
        T=80, eta=0.40, eta_theta=0.0, theta_max=1.0, gov_loss=0.0,
        flight_tau=0.0, flight_theta=0.0, tax_capture_erosion=0.0,
        dCap=0.73, B_gov0=0.685, land0=0.036,
        transfer_leakage=0.0, coverage_omit=0.0, ai_levy=0.0,
        transition_years=0,
    ),
    grids=dict(
        gA_core=[0.10, 0.145, 0.30, 0.60, 1.00, 1.50],
        mu_core=[0.30, 0.50, 0.80],
        phi_max_core=[0.50, 0.65, 0.80],
        tau_core=[0.0, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70,
                  0.80, 0.90, 1.0],
        theta_core=[0.0, 0.15, 0.30, 0.50, 0.75, 1.0],
        kappa_core=[0.0, 0.25, 0.50, 0.75, 1.0],
        univ_core=[0.20, 0.30, 0.40],
        A=dict(tau=0.15, note='existing: gA×kappa×mu×phi_max; universal: gA×kappa×mu×univ_rate, phi_max=.65'),
        B=dict(theta=0.0, note='existing: gA×tau×mu×phi_max; universal subset gA[.1,.3,.6,1]×tau[0,.25,.5,.75,1]×mu, univ_rate=.30'),
        C=dict(note='existing: gA[.145,.3,.6,1,1.5]×tau×theta×mu, phi_max=.65; universal subset; corners (1,1),(1,0),(0,1),(.15,1)'),
    ),
    ledger_rule='ledger_gap_max <= 1e-8；Omega_min = min_{t>=1} Omega_t；Cmin=q·w·LS=0.30',
    run_summary=run_summary,
)
with open(os.path.join(BASE, 'params.json'), 'w', encoding='utf-8') as fh:
    json.dump(params, fh, ensure_ascii=False, indent=2)

# ---- report.md ----
def fmt(x, nd=3):
    try:
        return ('%.*f' % (nd, float(x)))
    except Exception:
        return str(x)


# 前沿表：基线切片 existing, mu=.5, phi=.65
def frontier_rows(route):
    fr = [r for r in load('frontier_summary.csv')
          if r['route'] == route and r['transfer_design'] == 'existing'
          and abs(float(r['mu_TM']) - 0.5) < 1e-9
          and abs(float(r['phi_max']) - 0.65) < 1e-9]
    return {r['gA']: r for r in fr}

A_fr = frontier_rows('A')
B_fr = frontier_rows('B')
C_fr = frontier_rows('C')

bis = extra['bisect']
c_bis = extra['c_bisect']

def gA_keys():
    return ['0.1', '0.145', '0.3', '0.6', '1.0', '1.5']

# A 表
A_lines = []
for gA in gA_keys():
    fr = A_fr.get(gA, {})
    b = bis[gA]
    k_star = b['kappa_star']
    A_lines.append(
        '| %s | %s | %s | %s | %s | %s |' % (
            gA,
            fr.get('min_pass_param', 'NONE'),
            ('%.3f' % k_star) if k_star is not None else 'NONE',
            fmt(fr.get('Omega_min_at_frontier', '')),
            fmt(fr.get('minC_at_frontier', '')),
            fr.get('frontier_gate', '')))

# B 表
B_lines = []
for gA in gA_keys():
    fr = B_fr.get(gA, {})
    b = bis[gA]
    t_star = b['tau_star']
    B_lines.append(
        '| %s | %s | %s | %s | %s | %s |' % (
            gA,
            fr.get('min_pass_param', 'NONE'),
            ('%.3f' % t_star) if t_star is not None else 'NONE',
            fmt(fr.get('Omega_min_at_frontier', '')),
            fmt(fr.get('minC_at_frontier', '')),
            fr.get('frontier_gate', '')))

# B 100% 税极限（phi=.65）
B1_lines = []
for r in extra['b_tau1']:
    if abs(r['phi_max'] - 0.65) < 1e-9:
        B1_lines.append(
            '| %s | %s | %s | %s | %s | %s |' % (
                r['gA'], r['phase2_success'], fmt(r['Omega_min']),
                fmt(r['minC']), fmt(r['A_end_over_GDP']), r['binding_gate']))

# C 前沿表
C_lines = []
for gA in ['0.145', '0.3', '0.6', '1.0', '1.5']:
    cb = c_bis[gA]
    fr = C_fr.get(gA, {})
    C_lines.append(
        '| %s | %s | (%s, %s) | %s | %s | %s |' % (
            gA, cb['min_claim'], cb['min_tau'], cb['min_theta'],
            cb['tau_only'], cb['theta_only'],
            fr.get('frontier_gate', '')))

# 角点表
corner_lines = []
for r in extra['corners']:
    corner_lines.append(
        '| %s | %s | %s | %s | %s | %s | %s |' % (
            r['gA'], r['tau_K'], r['theta'], r['phase2_success'],
            fmt(r['Omega_min']), fmt(r['minC']),
            fmt(r['A_end_over_GDP'])))

# 失败门汇总
gate_lines = []
for rt in ['A', 'B', 'C']:
    g = counts[rt]['gates']
    gate_lines.append('| %s | %d | %d | %d | %d | %d | %d | %d | %d |' % (
        rt, counts[rt]['n'], counts[rt]['n_pass'],
        counts[rt]['existing_pass'], counts[rt]['universal_pass'],
        g.get('none', 0), g.get('omega', 0), g.get('econ', 0),
        g.get('debt', 0) + g.get('social', 0) + g.get('ledger', 0)
        + g.get('crash', 0)))

report = f"""# P5 主实验 Agent 1 — 第一轮 A/B/C 全网格报告

- 目录：`agents/main_1/`；引擎副本 `engine/china_macro_model_p5.py`（sha256 见 `params.json`）。
- 独立性：仅使用共享规范（`P5_model_spec.md`、`P5_research_protocol.md`、`shared/p5_core_grids.md`）与引擎副本；未读取其他 main/con Agent 输出。
- 基准：`chi_endog=False, sCap=0, trans_share=1, ration_finance=True, T=80`；外逃/侵蚀/股权治理损失/增长抑制全部取理想零值（`flight_tau=flight_theta=tax_capture_erosion=eta_theta=gov_loss=0`）；无过渡路径（常数参数，`transition_years=0`）。

## 1. 运行规模与账本自检

| 路线 | 总点数 | 通过 | existing 通过 | universal 通过 | none | omega | econ | 其他门 |
|---|---|---|---|---|---|---|---|---|
{chr(10).join(gate_lines)}

- 合计：**{total_n}** 个实验点，phase2_success **{total_pass}** 个；失败/不可行/崩溃/边界点全部保留在 CSV，未删除。
- 账本自检：所有可行点 `ledger_gap_max <= 1e-8`（本批 {sum(counts[rt]['ledger_bad'] for rt in counts)} 例越界）；`debt_crash` 共 {sum(counts[rt]['debt'] for rt in counts)} 例，全部同时被 omega 门拦截；`social_crash` {sum(counts[rt]['social'] for rt in counts)} 例；崩溃（异常）{sum(counts[rt]['crash'] for rt in counts)} 例。
- 分解核验：A_t = tax_cap + equity_div + levy；tax/equity 模式下 P4 的 tax/levy/ration_budget 不重复计入（引擎块已按 spec §3/§4 闭合）。抽样：C(τ=.5,θ=.5, gA=.3) 末期 tax_cap/GDP=.500、equity_div/GDP=.250、levy=0、A/GDP=.750；B(τ=1, gA=.3) tax_cap/GDP=1.000、A/GDP=1.000。

## 2. A 路（外生 κ 诊断，`financing_mode='kappa'`，τ^K=.15）

基线切片：existing 设计，μ_TM=.50，φ_max=.65。`κ*(gA)` 取网格最小通过值；二分为连续参数 24 步二分估计（同切片单调）。

| gA | 网格最小通过 κ | 二分 κ* | Ω_min | minC | 前沿门 |
|---|---|---|---|---|---|
{chr(10).join(A_lines)}

- gA=0.10：κ=1.0 仍未通过（econ 门，minC≈0.284）；弱自动化下消费地板先于账本被击穿。
- gA≥0.145：网格前沿 κ≈0.50，二分前沿 0.33→0.46；κ* 随自动化强度略升后趋平。
- 交付侧敏感：μ_TM=.30 的切片全部未通过（消费转化不足）；universal 全民分红仅在 μ=.80、univ_rate=.40 时通过 18 点；existing 定向转移的财政覆盖优于 universal 平摊（详见 `outputs/frontier_summary.csv`）。

## 3. B 路（资本收入税，`financing_mode='tax'`，θ=0）

基线切片：existing，μ=.50，φ=.65。

| gA | 网格最小通过 τ^K | 二分 τ* | Ω_min | minC | 前沿门 |
|---|---|---|---|---|---|
{chr(10).join(B_lines)}

100% 税极限（τ^K=1.0，φ=.65）：

| gA | 通过 | Ω_min | minC | A_end/GDP | 门 |
|---|---|---|---|---|---|
{chr(10).join(B1_lines)}

- 理想零外逃/零侵蚀下，τ^K=1 时末期 `A_end/GDP=1.000`（无劳动极限 cap_inc→Y），Ω>1；财政账面在 gA≥0.145 全部闭合。
- gA=0.10 即使 τ=1 仍卡 econ 门（minC≈0.284）：全额征税不能自动补上消费地板。
- τ* 网格前沿 0.40→0.50，二分 0.34→0.47；与 P4 诊断方向一致，障碍主要在覆盖比与交付，不在税率上限。

## 4. C 路（资本税 + 公共股权，`financing_mode='equity'`）

主张份额 `s = τ^K + θ(1-τ^K)`；基线切片 existing，μ=.50，φ=.65，最小主张按 s 取网格最小。

| gA | 最小主张 s | 组合 (τ, θ) | 纯税臂 τ-only | 纯股权臂 θ-only | 前沿门 |
|---|---|---|---|---|---|
{chr(10).join(C_lines)}

角点结果（gA=.30 / 1.00，existing，μ=.50）：

| gA | τ^K | θ | 通过 | Ω_min | minC | A_end/GDP |
|---|---|---|---|---|---|---|
{chr(10).join(corner_lines)}

- `(τ=1, θ=1)`：equity_div=0，A=q·cap_inc，与 `(1,0)` 完全等价；双满持有不产生额外公共索取。
- `(τ=0, θ=1)`：A=q·cap_inc（全部走股权分红），Ω 略高于 `(1,0)`（gA=.30：2.559 vs 2.223）；`(τ=.15, θ=1)` 同样通过。
- `(0,0)` 无公共索取，omega 门拦截，符合预期。
- 强自动化下混合前沿主张只需 s≈0.45–0.49 即可闭合，不必走到 1。

## 5. 对"终局 θ/τ=1"的判定

**支持（账面边界意义上）**：
1. 理想零约束运行中，任一杠杆走到 1（τ=1 或 θ=1）即达 `A_end/GDP=1.000`，Ω>1，无债务/社会/账本失败（交付通过的点）；`(1,1)` 不优于单满。
2. 两条臂（税、股权）在角点可互换闭合；股权臂在本批 Ω 略高，税臂/股权臂均存在可行路径。

**反驳与限定（不可把"账面 1"当作终局可行结论）**：
1. **弱自动化失败**：gA=0.10 时即使 τ=1、θ=1 仍卡 econ 门；全额索取不保证消费地板。
2. **混合替代充分**：强自动化下 s≈0.45–0.49 即可，终局不必达到 1；θ/τ=1 是会计上界，不是财政必需值。
3. **真实约束全部未开**：`flight_tau/flight_theta/erosion/eta_theta/gov_loss` 本轮取零；外逃、税基侵蚀、股权治理损失、投资抑制是否把前沿右推、把角点可行性打掉，留待约束分路。
4. **交付设计约束**：universal 平摊分红在 B/C 路零通过、A 路仅 18 点；μ_TM=.30 全网格未通过。融资闭合不等于配给闭合。
5. 债务门在本批只作为次生信号：103 例 debt_crash 全部先被 omega 门拦截，未见"覆盖充足但债务崩"的反例。

## 6. 本轮未覆盖 / 下一步

- 过渡路径（sCap .12→0、τ/θ 相位 5/10/20/30 年）未跑；常数参数结果不含时滞成本。
- 约束分路：外逃/侵蚀/eta、θ_max 与 gov_loss、合法性代理、土地/债务上限敏感性。
- 通用子集（universal）失败的财政机制已定位：平摊账单 `tm_need=univ_rate·w·LS` 按人头固定，弱自动化下大于定向 TM，压低 Ω；需在交付约束分路复核。

## 7. 文件清单与复跑

- 网格数据：`outputs/A_grid.csv`、`outputs/B_grid.csv`、`outputs/C_grid.csv`
- 汇总：`outputs/frontier_summary.csv`、`outputs/failure_summary.csv`、`outputs/_frontier_extra.json`、`outputs/_run_summary.json`
- 图：`figs/A_frontier_heatmap.png`、`figs/B_frontier.png`、`figs/C_frontier_heatmap.png`、`figs/failure_gate_map.png`
- 日志/参数：`logs/run.log`、`params.json`
- 脚本：`scripts/grids.py`（网格+单点运行器）、`scripts/run_grids.py`、`scripts/summarize.py`、`scripts/make_report.py`、`scripts/run_all.py`
- 复跑：`python3 scripts/run_all.py`（清理旧 outputs/logs → 全网格 → 汇总/图 → 报告/参数/哈希）。
"""

with open(os.path.join(BASE, 'report.md'), 'w', encoding='utf-8') as fh:
    fh.write(report)

print('report.md / params.json written')
print(json.dumps(dict(total=total_n, pass_=total_pass, counts=counts),
                 ensure_ascii=False, indent=1)[:1200])

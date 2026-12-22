"""P4 候选模型擂台（model zoo，Plan A 净成本覆盖口径）。

候选（均为同一 simulation 内核，只换开关/判据）：
  M0  CE rev16 基线            : ration_finance=False, ts=0, 旧 CE 判据（outcome==smooth，含 h=10 早期就业门）
  M1  CE + 配给预算接入(旧门)  : ration_finance=True, ts=0, 仍用旧 CE 判据
  M2  Plan A 判据(纯工赈)       : ration_finance=True, ts=0, 判据=净成本覆盖 Ω≥1 + 消费地板 + 无 debt/social
  M3  Plan A 判据(混合 ts=.5)   : M2 + trans_share=.5, approp_rate=.50
  M3b Plan A 判据(混合 ts=.5, kappa=.55): M3 at a higher appropriation share (Table 4 row)
  M4  Plan A 判据(纯转移 ts=1)  : M2 + trans_share=1.0
  M8  混合通道但不接预算(ts=.5) : ration_finance=False, ts=.5, 旧 CE 判据
临界速度 g*_A 的定义：从 g_A=0.001 起，判据仍对所有更低速度成立的最大速度，
即首次失败阈值（first-failure threshold）。0.001 步长扫描定位首次 pass→fail 区间，
再二分加密到 24 次，不复用单调性假设；若 [0.001,1.0] 全部通过且 gA=1.5 通过，记 1.50
（测试极限）。由于 Plan A 下 M3 在 gA≈1.15–1.32 有非单调失败岛，脚本另写
outputs/p4_zoo_passset.csv：对 M2/M3/M3b/M4 在 [0.001,1.50] 上 0.001 步长全程扫描的
通过/失败区间，供正文脚注与审计逐条引用。
输出 outputs/p4_zoo_ceiling.csv, outputs/p4_zoo_gA_grid.csv, outputs/p4_zoo_passset.csv
"""
import csv, os, importlib.util, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('m', os.path.join(HERE, 'china_macro_model_p4.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


def P(**kw):
    base = dict(tau=0.15, chi_endog=False, ration_finance=True, trans_share=0.5, approp_rate=0.5)
    base.update(kw); return m.ChinaParams(**base)


def ok(r, mode):
    if mode == 'ce':
        return r['outcome'] == 'smooth'
    if mode == 'planA':
        return bool(r['phase2_success'])
    raise ValueError(mode)


def binding_reason(r):
    """Plan A 失败原因定位（顺序：覆盖 → 消费地板 → 债务 → 社会压力）。"""
    if r['omega_min'] < 1.0 - 1e-12:
        return 'omega'
    if r['minC'] < r['Cmin'] - 1e-12:
        return 'econ'
    if r['debt_crash']:
        return 'debt'
    if r['social_crash']:
        return 'social'
    return 'none'


CAND = [
 ('M0', 'CE rev16 基线(旁路配给, 旧门)',    dict(ration_finance=False, trans_share=0.0), 'ce'),
 ('M1', 'CE+配给预算接入(仍用旧门)',        dict(ration_finance=True,  trans_share=0.0), 'ce'),
 ('M2', 'Plan A 判据(纯工赈)',              dict(ration_finance=True,  trans_share=0.0), 'planA'),
 ('M3', 'Plan A 判据(混合 ts=.5)',          dict(ration_finance=True,  trans_share=0.5), 'planA'),
 ('M3b', 'Plan A 判据(混合 ts=.5, kappa=.55)', dict(ration_finance=True, trans_share=0.5, approp_rate=0.55), 'planA'),
 ('M4', 'Plan A 判据(纯转移 ts=1)',         dict(ration_finance=True,  trans_share=1.0), 'planA'),
 ('M8', '混合通道不接预算(ts=.5)',          dict(ration_finance=False, trans_share=0.5), 'ce'),
]


def ceiling(kw, mode, hi=1.00, nscan=999):
    """First-failure threshold: largest g such that ok holds for all g' <= g on [0.001, hi].

    A 0.001-step scan locates the first pass-to-fail bracket; bisection refines it.
    This is robust to disconnected pass sets, unlike plain bisection on [0.001, hi].
    """
    lo, up = 0.001, hi
    if not ok(m.simulate_china(P(gA=lo, **kw)), mode):
        return 0.0
    if ok(m.simulate_china(P(gA=up, **kw)), mode):
        return up
    prev = lo
    fail = None
    for i in range(1, nscan + 1):
        g = lo + (up - lo) * i / nscan
        if not ok(m.simulate_china(P(gA=g, **kw)), mode):
            fail = g
            break
        prev = g
    if fail is None:
        fail = up
    for _ in range(24):
        mid = 0.5 * (prev + fail)
        if ok(m.simulate_china(P(gA=mid, **kw)), mode): prev = mid
        else: fail = mid
    return prev


ceil_rows = []
for cid, name, kw, mode in CAND:
    ce = ceiling(kw, mode)
    g_eval = ce * 0.999
    if ce == 1.00 and ok(m.simulate_china(P(gA=1.50, **kw)), mode):
        ce = 1.50
        g_eval = 1.50
    r = m.simulate_china(P(gA=g_eval, **kw))
    r_bind = m.simulate_china(P(gA=ce + 0.002, **kw))
    gate = r_bind['crash_type'] if mode == 'ce' else binding_reason(r_bind)
    ceil_rows.append(dict(model=cid, name=name, criterion=mode, gA_star=round(ce, 4),
                          minC_at_star=round(float(r['minC']), 4),
                          omega_min=round(float(r['omega_min']), 4),
                          Bmax=round(float(r['debt_ratio_max']), 4),
                          Hmax=round(float(r['h_debt_ratio_max']), 4),
                          sLmin9=round(float(np.min(r['sL'][1:10])), 4),
                          binding_gate=gate,
                          Cend=round(float(r['C'][-1]), 4),
                          ES_end=round(float(r['ES'][-1]), 4),
                          EW_end=round(float(r['EW'][-1]), 4),
                          tmrec_end=round(float(r['tm_recipients'][-1]), 4),
                          pass_at_1p5=bool(ok(m.simulate_china(P(gA=1.50, **kw)), mode))))

with open(os.path.join(HERE, 'outputs', 'p4_zoo_ceiling.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(ceil_rows[0].keys())); w.writeheader(); w.writerows(ceil_rows)

GRID_GA = (0.05, 0.10, 0.14, 0.144, 0.145, 0.16, 0.20, 0.30, 0.40, 0.50, 0.60,
           0.80, 1.00, 1.15, 1.20, 1.25, 1.30, 1.40, 1.50)
grid_rows = []
for cid, name, kw, mode in CAND:
    for g in GRID_GA:
        r = m.simulate_china(P(gA=g, **kw))
        grid_rows.append(dict(model=cid, gA=g, pass_own=bool(ok(r, mode)),
                              outcome=r['outcome'], crash=r['crash_type'],
                              minC=round(float(r['minC']), 4),
                              omega_min=round(float(r['omega_min']), 4),
                              cov_gross=round(float(r['cov_actual_min']), 4),
                              sLmin9=round(float(np.min(r['sL'][1:10])), 4),
                              Bmax=round(float(r['debt_ratio_max']), 4),
                              Cend=round(float(r['C'][-1]), 4)))
with open(os.path.join(HERE, 'outputs', 'p4_zoo_gA_grid.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(grid_rows[0].keys())); w.writeheader(); w.writerows(grid_rows)

# 0.001-step pass-set scan on [0.001, 1.50] for the four Plan A models (non-monotonic islands)
gs_scan = np.round(np.arange(0.001, 1.5005, 0.001), 4)
ps_rows = []
for cid, name, kw, mode in CAND:
    if mode != 'planA':
        continue
    ps = np.array([ok(m.simulate_china(P(gA=float(g), **kw)), mode) for g in gs_scan])
    start = gs_scan[0]; cur = bool(ps[0])
    for i in range(1, len(gs_scan)):
        if bool(ps[i]) != cur:
            ps_rows.append(dict(model=cid, gA_from=float(start), gA_to=float(gs_scan[i - 1]),
                                pass_own=cur))
            start = gs_scan[i]; cur = bool(ps[i])
    ps_rows.append(dict(model=cid, gA_from=float(start), gA_to=float(gs_scan[-1]),
                        pass_own=cur))
with open(os.path.join(HERE, 'outputs', 'p4_zoo_passset.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['model', 'gA_from', 'gA_to', 'pass_own']); w.writeheader(); w.writerows(ps_rows)

print('%-4s %-34s %-6s %8s %7s %7s %-8s %6s %6s' % ('id', 'name', 'crit', 'gA*', 'minC*', 'Omega*', 'binding', 'Bmax', 'Hmax'))
for d in ceil_rows:
    print('%-4s %-34s %-6s %8.4f %7.4f %7.3f %-8s %6.3f %6.3f' % (
        d['model'], d['name'], d['criterion'], d['gA_star'], d['minC_at_star'], d['omega_min'],
        d['binding_gate'], d['Bmax'], d['Hmax']))
print('\npass-set intervals (0.001-step scan on [0.001, 1.50]):')
for d in ps_rows:
    print('  %-4s %8.3f - %8.3f  pass=%s' % (d['model'], d['gA_from'], d['gA_to'], d['pass_own']))
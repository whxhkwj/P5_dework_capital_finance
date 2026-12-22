"""P4 E6：桥接借款变体（按需提取版，Plan A 净成本缺口口径）
规则：t<bridge_window 时，每期提款 = min(bridge_add*GDP[t], 当期净成本缺口)；
      Plan A 缺口 = max(0, B_net_t - A_avail_t)（无桥运行给出），B_net = es_fiscal + w_W·EW + TM，
      A_avail = κ·Y_t；不借无缺口之款。
参数：bridge_add∈{0,.005,.01,.015,.02,.03}、bridge_rate=.04、bridge_repay=.05
速度：{0.56, 0.66, 0.68, 0.80, 0.96, 1.00}（TASK_SPEC_PLAN_A 的测试网格）+ 1.20（Plan A 下
      κ=.50 混合制唯一的覆盖绑定失败岛，用于检验设施在有缺口时确实工作）。
输出 outputs/p4_e6_bridge.csv
"""
import csv, os, importlib.util, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('m', os.path.join(HERE, 'china_macro_model_p4.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


def sim(g, b, **kw):
    p = m.ChinaParams(tau=0.15, chi_endog=False, gA=g, trans_share=0.5,
                      ration_finance=True, approp_rate=0.50, bridge_add=b, **kw)
    return m.simulate_china_ondemand(p) if b > 0 else m.simulate_china(p)


GA_BRIDGE = (0.56, 0.66, 0.68, 0.80, 0.96, 1.00, 1.20)
rows = []
for g in GA_BRIDGE:
    r0 = sim(g, 0.0)
    gap = np.maximum(0.0, r0['B_net_arr'] - r0['A_avail_arr'])
    for b in (0.0, 0.005, 0.01, 0.015, 0.02, 0.03):
        r = sim(g, b)
        sp = r['bridge_stock_path']; gdp = r['GDP']
        ipk = int(np.argmax(sp)); peak_lvl = float(sp[ipk])
        peak_ratio0 = peak_lvl / gdp[0]
        peak_ratio_cur = peak_lvl / gdp[ipk] if gdp[ipk] > 0 else 0.0
        rows.append(dict(gA=g, bridge_add=b,
                         ok=bool(r['phase2_success']),
                         omega_min=round(float(r['omega_min']), 4),
                         minC=round(float(r['minC']), 4),
                         bridge_peak=round(peak_lvl, 4),
                         bridge_peak_t=int(ipk),
                         bridge_peak_initgdp=round(peak_ratio0, 4),
                         bridge_peak_curgdp=round(peak_ratio_cur, 4),
                         bridge_stock_end=round(float(r['bridge_stock_end']), 6),
                         bridge_interest_total=round(float(r['bridge_interest_total']), 5),
                         gap_period_total_no_bridge=round(float(gap.sum()), 4),
                         gap_peak_no_bridge=round(float(gap.max()), 4),
                         gap_peak_t=int(np.argmax(gap)) if gap.max() > 0 else -1))
with open(os.path.join(HERE, 'outputs', 'p4_e6_bridge.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
for r in rows:
    if r['bridge_add'] in (0.0, 0.02):
        print(r)
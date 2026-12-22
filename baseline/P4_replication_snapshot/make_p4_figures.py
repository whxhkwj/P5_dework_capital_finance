# -*- coding: utf-8 -*-
"""P4 论文五张主图（Plan A 净成本覆盖口径；矢量 PDF + 300dpi PNG，英文标注，可直接进 LaTeX/Word）。
fig1 ceiling comparison bar
fig2 kappa*(gA, tau) frontier + shock-proof region
fig3 channel trade-off: kappa* vs minC by tau
fig4 time paths at gA=0.5 (kappa=.50 vs .55)
fig5 sensitivity: wW, resp, sCap
"""
import os, csv, importlib.util
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as _fm
from matplotlib.ticker import FormatStrFormatter

# The sandbox's site-level font patch (aio-mpl-fontconfig) redirects every font
# lookup to a CJK TTC, which makes matplotlib embed Type 3 glyphs in the PDF.
# Restore the stock lookup so the figures use the bundled DejaVu Sans (TrueType)
# and embed as Type 42; text metrics are those of the stock matplotlib default.
if getattr(_fm.FontManager.findfont, '_aio_mpl_fontconfig_patched', False):
    def _stock_findfont(self, prop, fontext='ttf', directory=None,
                        fallback_to_default=True, rebuild_if_missing=True):
        rc_params = [matplotlib.rcParams['font.%s' % k] for k in (
            'family', 'style', 'variant', 'weight', 'stretch', 'size',
            'serif', 'sans-serif', 'cursive', 'fantasy', 'monospace')]
        rc_params = tuple(tuple(e) if isinstance(e, list) else e for e in rc_params)
        out = _fm.FontManager._findfont_cached(
            self, prop, fontext, directory, fallback_to_default,
            rebuild_if_missing, rc_params)
        if hasattr(out, 'to_exception'):
            raise out.to_exception()
        return out
    _fm.FontManager.findfont = _stock_findfont
    _fm.findfont = _fm.fontManager.findfont
    import matplotlib._mathtext as _mt
    _mt.findfont = _fm.fontManager.findfont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'outputs')
FIG = os.path.join(HERE, 'figures')
os.makedirs(FIG, exist_ok=True)
spec = importlib.util.spec_from_file_location('m', os.path.join(HERE, 'china_macro_model_p4.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 9,
    'axes.spines.top': False, 'axes.spines.right': False,
    'axes.grid': True, 'grid.alpha': 0.28, 'grid.linewidth': 0.6,
    'figure.dpi': 120, 'savefig.bbox': 'tight',
    'pdf.fonttype': 42, 'ps.fonttype': 42,
})
C = dict(blue='#1f4e79', orange='#c55a11', green='#2e7d32', red='#b22222',
         gray='#7f7f7f', purple='#5b2c6f', teal='#0e6655')


def save(fig, name):
    fig.savefig(os.path.join(FIG, name + '.pdf'))
    fig.savefig(os.path.join(FIG, name + '.png'), dpi=300)
    plt.close(fig)
    print('saved', name)


# ---------------- fig1: ceiling comparison ----------------
bars = [
    ('Companion baseline\n(out-of-budget ration)', 0.1442, False, '0.144'),
    ('In-budget appropriation\n(companion criterion)', 0.1487, False, '0.149'),
    ('Net-cost coverage\nworkfare only ($\\tau$=0)', 0.4040, False, '0.404'),
    ('Net-cost coverage\nmixed ($\\tau$=.5, $\\kappa$=.50)', 1.50, True, '>= 1.5*'),
    ('Mixed ($\\tau$=.5, $\\kappa$=.55)', 1.50, True, '>= 1.5'),
    ('Pure transfer ($\\tau$=1, $\\kappa$=.50)', 1.50, True, '>= 1.5'),
    ('Mixed ($\\tau$=.5)\nno in-budget financing', 0.0, False, '0'),
]
fig, ax = plt.subplots(figsize=(7.0, 3.9))
y = np.arange(len(bars))[::-1]
for yy, (lab, v, cap, txt) in zip(y, bars):
    col = C['green'] if cap else (C['gray'] if v < 0.2 else C['blue'])
    ax.barh(yy, v, color=col, alpha=0.85, height=0.62,
            hatch='///' if cap else None, edgecolor='white' if cap else 'none')
    ax.text(v + 0.02, yy, txt, va='center', ha='left', fontsize=8.5)
ax.set_yticks(y); ax.set_yticklabels([b[0] for b in bars], fontsize=8)
ax.set_xlim(0, 1.75); ax.set_xlabel('Critical substitution speed $g_A^*$')
ax.axvline(0.1442, color=C['red'], ls=':', lw=1)
ax.set_title('Critical substitution speed by model variant', fontsize=9.5, loc='left')
save(fig, 'fig1_ceiling_bar')

# ---------------- fig2: kappa* frontier ----------------
rows = list(csv.DictReader(open(os.path.join(OUT, 'p4_e7_highspeed_frontier.csv'))))
taus = [0.0, 0.25, 0.5, 0.75, 1.0]
gs = sorted(set(float(r['gA']) for r in rows))
cols = [C['blue'], C['teal'], C['orange'], C['purple'], C['red']]
env = {ts: max(float(r['kappa_star']) for r in rows if abs(float(r['trans_share']) - ts) < 1e-9) for ts in taus}
fig, ax = plt.subplots(figsize=(6.6, 4.0))
for j, ts in enumerate(taus):
    v = [float(r['kappa_star']) for r in rows if abs(float(r['trans_share']) - ts) < 1e-9]
    ax.plot(gs, v, '-o', ms=2.4, lw=1.6, color=cols[j], label='$\\tau$ = %.2f ($\\bar{\\kappa}$=%.4f)' % (ts, env[ts]))
ax.axhspan(env[0.0], 0.64, color=C['green'], alpha=0.12)
ax.text(0.12, 0.585, 'shock-proof region: $\\kappa \\geq$ %.4f' % env[0.0], color=C['green'], fontsize=8.0)
ax.set_xlim(0.08, 1.56); ax.set_ylim(0.25, 0.64)
ax.set_xlabel('AI substitution speed $g_A$'); ax.set_ylabel('Critical appropriation share $\\kappa^*(g_A,\\tau)$')
ax.set_title('Critical claim share by substitution speed and transfer share', fontsize=9.2, loc='left')
ax.legend(loc='lower right', frameon=False, fontsize=7.0, ncol=2)
save(fig, 'fig2_kappa_frontier')

# ---------------- fig3: channel trade-off ----------------
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.3), sharex=True)
gsel = [(0.145, 'o'), (0.30, 's'), (0.60, '^')]
gc = [C['blue'], C['orange'], C['red']]
for (g, mk), cc in zip(gsel, gc):
    sub = [r for r in rows if abs(float(r['gA']) - g) < 1e-6]
    t = [float(r['trans_share']) for r in sub]
    a1.plot(t, [float(r['kappa_star']) for r in sub], '-' + mk, ms=4, color=cc, label='$g_A$=%.3f' % g)
    a2.plot(t, [float(r['minC_at_star']) for r in sub], '-' + mk, ms=4, color=cc, label='$g_A$=%.3f' % g)
a1.set_xlabel('Transfer share $\\tau$'); a1.set_ylabel('$\\kappa^*(g_A,\\tau)$')
a1.set_title('Fiscal cost falls with $\\tau$', fontsize=9, loc='left')
a1.legend(frameon=False, fontsize=7.5)
a1.set_xticks(taus)
a2.axhline(0.30, color='k', ls='--', lw=1); a2.text(0.02, 0.305, 'floor $C^{min}$=0.30', fontsize=7)
a2.set_xlabel('Transfer share $\\tau$'); a2.set_ylabel('min $C_t$ at $\\kappa^*(g_A,\\tau)$')
a2.set_title('Consumption margin falls with $\\tau$', fontsize=9, loc='left')
a2.set_xticks(taus); a2.set_ylim(0.25, 0.9)
fig.tight_layout()
save(fig, 'fig3_channel_tradeoff')

# ---------------- fig4: time paths ----------------
def sim(g, ts, k, **kw):
    return m.simulate_china(m.ChinaParams(tau=0.15, chi_endog=False, gA=g, trans_share=ts,
                                          ration_finance=True, approp_rate=k, **kw))
r50 = sim(0.50, 0.5, 0.50); r55 = sim(0.50, 0.5, 0.55)
Tz = 36; tt = np.arange(Tz)
fig, axs = plt.subplots(2, 2, figsize=(7.2, 4.8), sharex=True)
for ax, key, lab, floor in [
    (axs[0, 0], 'C', 'Consumption $C_t$', 0.30),
    (axs[0, 1], 'Omega_arr', 'Coverage $\\Omega_t = \\kappa Y_t / B^{net}_t$', 1.0),
    (axs[1, 0], 'sL', 'Market employment share $L_t^D/\\bar{L}$', 0.50),
    (axs[1, 1], 'debt_ratio', '$B^{gov}_t / GDP_t$', 0.73)]:
    if key == 'debt_ratio':
        v50 = np.array(r50['B_gov']) / np.array(r50['GDP']); v55 = np.array(r55['B_gov']) / np.array(r55['GDP'])
    else:
        v50 = np.array(r50[key]); v55 = np.array(r55[key])
    ax.plot(tt, v50[:Tz], color=C['blue'], lw=1.6, label='$\\kappa$=0.50')
    ax.plot(tt, v55[:Tz], color=C['orange'], lw=1.6, ls='--', label='$\\kappa$=0.55')
    ax.axhline(floor, color=C['red'], ls=':', lw=1.1)
    ax.set_title(lab, fontsize=9.0 if key != 'Omega_arr' else 8.4, loc='left')
    ax.set_xlim(0, Tz - 1)
axs[1, 0].set_xlabel('period $t$'); axs[1, 1].set_xlabel('period $t$')
axs[0, 0].legend(frameon=False, fontsize=7.5, loc='upper right')
axs[0, 0].annotate('floor 0.30', xy=(1.0, 0.32), fontsize=7, color=C['red'])
axs[0, 1].annotate('$\\Omega\\geq 1$', xy=(2, 1.12), fontsize=7, color=C['red'])
axs[0, 1].set_ylim(0.9, 2.6)
axs[1, 0].annotate('early gate 0.50', xy=(1.2, 0.54), fontsize=7, color=C['red'])
axs[1, 1].annotate('$d^{cap}$=0.73', xy=(20, 0.745), fontsize=7, color=C['red'])
fig.suptitle('Time paths at $g_A$=0.50, $\\tau$=0.50', fontsize=9.5, x=0.02, ha='left')
fig.tight_layout(rect=(0, 0, 1, 0.96))
save(fig, 'fig4_time_paths')

# ---------------- fig5: sensitivity ----------------
sens = list(csv.DictReader(open(os.path.join(OUT, 'p4_e4_sensitivity.csv'))))


def series(block, ts, g, param=None):
    xs, ys = [], []
    for d in sens:
        if d['block'] != block: continue
        if param is not None and d['param'] != param: continue
        if abs(float(d['trans_share']) - ts) > 1e-9: continue
        if abs(float(d['gA']) - g) > 1e-6: continue
        if d['kappa_star'] == '': continue
        xs.append(float(d['value'])); ys.append(float(d['kappa_star']))
    o = np.argsort(xs); return np.array(xs)[o], np.array(ys)[o]


fig, axs = plt.subplots(1, 3, figsize=(10.2, 3.5))
ax = axs[0]
for g, cc, mk in [(0.145, C['blue'], 'o'), (0.30, C['orange'], 's'), (0.60, C['red'], '^')]:
    x, yv = series('wW', 0.0, g)
    x2, y2 = series('wW', 0.5, g)
    ax.plot(x, yv, '-' + mk, ms=4, color=cc, label='$g_A$=%.3f, $\\tau$=0' % g)
    ax.plot(x2, y2, '--' + mk, ms=4, color=cc, mfc='white', label='$g_A$=%.3f, $\\tau$=.5' % g)
ax.set_title('(a) Workfare wage $w_W$ ($\\tau$=0 solid, .5 dashed)', fontsize=8.5, loc='left')
ax.set_xlabel('$w_W$'); ax.set_ylabel('$\\kappa^*$'); ax.legend(frameon=False, fontsize=5.5, ncol=3, loc='upper center', bbox_to_anchor=(0.5, -0.24))
ax = axs[1]
for g, cc, mk in [(0.145, C['blue'], 'o'), (0.30, C['orange'], 's'), (0.60, C['red'], '^')]:
    x, yv = series('resp', 0.5, g)
    ax.plot(x, yv, '-' + mk, ms=4, color=cc, label='$\\tau$=.5, $g_A$=%.3f' % g)
ax.set_title('(b) Transfer responsiveness $\\rho$', fontsize=8.5, loc='left')
ax.set_xlabel('$\\rho$'); ax.set_ylabel('$\\kappa^*$'); ax.legend(frameon=False, fontsize=6.5)
ax = axs[2]
for ts, cc, mk in [(0.0, C['blue'], 'o'), (0.5, C['orange'], 's')]:
    x, yv = series('sCap', ts, 0.30); x2, y2 = series('sCap', ts, 0.60)
    ax.plot(x, yv, '-' + mk, ms=4, color=cc, label='$g_A$=0.30, $\\tau$=%.1f' % ts)
    ax.plot(x2, y2, '--' + mk, ms=4, color=cc, mfc='white', label='$g_A$=0.60, $\\tau$=%.1f' % ts)
ax.set_title('(c) State reservoir capacity $s^{cap}$', fontsize=8.5, loc='left')
ax.set_xlabel('$s^{cap}$'); ax.set_ylabel('$\\kappa^*$'); ax.legend(frameon=False, fontsize=6.0, loc='upper right')
save(fig, 'fig5_sensitivity')
print('done')
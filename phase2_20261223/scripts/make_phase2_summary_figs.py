# -*- coding: utf-8 -*-
import os
import pandas as pd, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
BASE='/home/user/p2_work/P5_work_20261222/phase2_20261223'
OUT=os.path.join(BASE,'results','figs'); os.makedirs(OUT,exist_ok=True)
# 1 full-grid success rates
fg=pd.read_csv(os.path.join(BASE,'results','Phase2_fullgrid_counts.csv'))
g=fg[fg.calibration!='ALL'].copy()
order=['p2_capital','p2_buyout','p2_global','p2_delivery','p2_politics']
cal_order=['low','base','high']
fig,ax=plt.subplots(figsize=(11,5.5))
w=.25
for i,cal in enumerate(cal_order):
    vals=[]
    for a in order:
        q=g[(g.agent==a)&(g.calibration==cal)]
        vals.append(q.success_rate.iloc[0] if len(q) else np.nan)
    ax.bar(np.arange(len(order))+(i-1)*w,vals,w,label=cal)
ax.set_xticks(np.arange(len(order))); ax.set_xticklabels(['capital','buyout','global','delivery','politics'])
ax.set_ylabel('full-grid phase2_success rate'); ax.set_ylim(0,1); ax.legend(title='calibration'); ax.set_title('Phase 2 full-grid success rate by agent and calibration')
ax.grid(axis='y',alpha=.3)
plt.tight_layout(); plt.savefig(os.path.join(OUT,'fig0_fullgrid_success.png'),dpi=160); plt.close()
# 2 terminal scatter
tc=pd.read_csv(os.path.join(BASE,'results','canonical','Phase2_terminal_canonical.csv'))
tc=tc[tc.terminal.notna()&tc.terminal.astype(str).ne('nan')].copy()
# restrict to canonical agents capital/buyout/global; politics all same minC
fig,ax=plt.subplots(figsize=(9,6.5))
colors={'T_tax':'#d62728','T_equity':'#1f77b4','T_mixed':'#2ca02c','T_buyout':'#9467bd','T_dual':'#7f7f7f'}
for term,c in colors.items():
    q=tc[tc.terminal==term]
    if not len(q): continue
    lab='T_public_full (τ=1,θ=1; accounting limit)' if term=='T_dual' else term
    ax.scatter(q.A_end_over_GDP,q.minC_ratio,s=55,alpha=.75,label=lab,color=c,edgecolor='white',
               marker='x' if term=='T_dual' else 'o')
ax.axhline(1,color='k',ls='--',lw=1,label='consumption floor (minC_ratio=1)')
ax.axvline(1,color='gray',ls=':',lw=1,label='A/GDP=1')
ax.set_xlabel('A_end / GDP'); ax.set_ylabel('minC_ratio = min_t C_t / C_floor'); ax.set_title('Phase 2 terminal comparison (canonical): public claim vs consumption floor')
ax.legend(fontsize=8,ncol=2); ax.grid(alpha=.3)
plt.tight_layout(); plt.savefig(os.path.join(OUT,'fig1_terminal_scatter.png'),dpi=160); plt.close()
# 3 global m
gl=pd.read_csv(os.path.join(BASE,'agents/p2_global/outputs/model_grid.csv'))
q=gl[(gl.calibration=='base')&(gl.gA==.3)&(gl.theta==1)&(gl.tau_K==0)]
fig,ax=plt.subplots(figsize=(8,5))
for inst,c in [('unilateral','#d62728'),('fragmented','#ff7f0e'),('coordination','#1f77b4'),('capital_control','#2ca02c')]:
    z=q[q.scenario==inst].sort_values('m')
    ax.plot(z.m,z.Omega_min,marker='o',label=inst,color=c)
ax.axhline(1,color='k',ls='--',lw=1)
ax.set_xlabel('mobile capital share m'); ax.set_ylabel('Omega_min (θ=1, τ=0)'); ax.set_title('Global constraint: θ=1 feasibility vs mobility and institution (base, gA=.30)')
ax.legend(); ax.grid(alpha=.3); plt.tight_layout(); plt.savefig(os.path.join(OUT,'fig2_global_m_theta1.png'),dpi=160); plt.close()
# 4 buyout low horizon
by=pd.read_csv(os.path.join(BASE,'agents/p2_buyout/outputs/model_grid.csv'))
q=by[(by.route=='D')&(by.calibration=='low')&(by.viable.astype(str).str.lower()=='true')].copy()
if 'debt_peak' in q.columns:
    q['debt_peak_use']=q['debt_peak']
elif 'debt_peak_over_GDP' in q.columns:
    q['debt_peak_use']=q['debt_peak_over_GDP']
else: q['debt_peak_use']=q['debt_end_over_GDP']
fig,axs=plt.subplots(1,2,figsize=(11,4.8))
for order,c in [('expropriation','#7f7f7f'),('buyout-first','#d62728'),('mixed','#2ca02c'),('tax-first','#1f77b4')]:
    z=q[q.policy_order==order]
    if not len(z): continue
    agg=z.groupby('buyout_year').agg(debt=('debt_peak_use','median'),mc=('minC','median')).reset_index()
    axs[0].plot(agg.buyout_year,agg.debt,marker='o',label=order,color=c)
    axs[1].plot(agg.buyout_year,agg.mc/0.30,marker='o',label=order,color=c)  # canonical minC_ratio (buyout minC is C/GDP, floor .30)
axs[0].set_title('low calibration: debt peak vs horizon (viable)'); axs[0].set_xlabel('buyout horizon H (years)'); axs[0].set_ylabel('median debt peak / GDP')
axs[1].axhline(1,color='k',ls='--',lw=1)
axs[1].set_title('low calibration: consumption floor ratio vs horizon (viable)'); axs[1].set_xlabel('buyout horizon H (years)'); axs[1].set_ylabel('median minC_ratio')
for a in axs: a.grid(alpha=.3); a.legend(fontsize=8)
plt.tight_layout(); plt.savefig(os.path.join(OUT,'fig3_buyout_low_horizon.png'),dpi=160); plt.close()
print('done')

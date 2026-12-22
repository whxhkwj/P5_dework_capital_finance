# -*- coding: utf-8 -*-
"""Assemble P5 panorama: canonical core grid, cross-agent audit, key tables, anchors, figures."""
import os, json, hashlib, importlib.util
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
BASE='/home/user/p2_work/P5_work_20261222'
OUT=os.path.join(BASE,'results','P5_panorama'); FIG=os.path.join(OUT,'figs'); LOG=os.path.join(OUT,'logs')
for d in (OUT,FIG,LOG): os.makedirs(d,exist_ok=True)

def norm(df):
    df=df.copy()
    for c in ['kappa','univ_rate']:
        if c in df: df[c]=pd.to_numeric(df[c],errors='coerce').fillna(0.0)
    if 'transfer_design' in df: df.loc[df.transfer_design=='existing','univ_rate']=0.0
    return df
keys=['route','gA','kappa','tau_K','theta','mu_TM','phi_max','transfer_design','univ_rate']
# ---- core grids: main_2 canonical (main_3 identical; main_1 identical + extra corner probes/dups)
core={}
for f in ['A_grid.csv','B_grid.csv','C_grid.csv']:
    d=norm(pd.read_csv(os.path.join(BASE,'agents','main_2','outputs',f))); d['canonical_agent']='main_2'; core[f[0]]=d
core_df=pd.concat([core[r] for r in ['A','B','C']],ignore_index=True)
core_df['_k']=core_df[keys].astype(str).agg('|'.join,axis=1)
core_df=core_df.drop_duplicates('_k').drop(columns=['_k'])
core_df.to_csv(os.path.join(OUT,'unified_core_grid.csv'),index=False)
# cross agent audit
audit=[]
for r in ['A','B','C']:
    f=f'{r}_grid.csv'; ds={a:norm(pd.read_csv(os.path.join(BASE,'agents',a,'outputs',f))) for a in ['main_1','main_2','main_3']}
    for a,d in ds.items(): d['_k']=d[keys].astype(str).agg('|'.join,axis=1)
    ref=ds['main_2'].drop_duplicates('_k').set_index('_k')
    for a in ['main_1','main_3']:
        x=ds[a].drop_duplicates('_k').set_index('_k'); common=ref.index.intersection(x.index); only_ref=ref.index.difference(x.index); only_x=x.index.difference(ref.index)
        mism=0; maxdiff=0.0
        for m in ['phase2_success','Omega_min','minC','ledger_gap_max','A_end_over_GDP','B_end_over_GDP']:
            if m in ref and m in x:
                a1=ref.loc[common,m]; a2=x.loc[common,m]
                if m=='phase2_success': mism += int((a1.astype(str)!=a2.astype(str)).sum())
                else:
                    diff=np.abs(pd.to_numeric(a1)-pd.to_numeric(a2)); mism += int((diff>1e-9).sum()); maxdiff=max(maxdiff,float(diff.max()))
        audit.append(dict(route=r,reference='main_2',compared=a,rows_ref=len(ds['main_2']),rows_compared=len(ds[a]),common_unique=len(common),only_ref=len(only_ref),only_compared=len(only_x),mismatch_rows=mism,max_abs_diff=maxdiff,duplicate_keys_compared=int(ds[a].duplicated('_k').sum())))
audit_df=pd.DataFrame(audit); audit_df.to_csv(os.path.join(OUT,'cross_agent_audit.csv'),index=False)
# extra corner probes from main_1
m1=norm(pd.read_csv(os.path.join(BASE,'agents','main_1','outputs','C_grid.csv'))); m1['_k']=m1[keys].astype(str).agg('|'.join,axis=1)
extra=m1.drop_duplicates('_k')[~m1.drop_duplicates('_k')._k.isin(core['C']['_k'])].copy() if '_k' in core['C'].columns else None
# core['C'] may not have _k now; recompute
c2=core['C'].copy(); c2['_k']=c2[keys].astype(str).agg('|'.join,axis=1)
extra=m1.drop_duplicates('_k')[~m1.drop_duplicates('_k')._k.isin(c2['_k'])].drop(columns=['_k'])
extra.to_csv(os.path.join(OUT,'corner_probes_main1_extra.csv'),index=False)

# ---- anchor recomputation with root engine
spec=importlib.util.spec_from_file_location('p5',os.path.join(BASE,'engine','china_macro_model_p5.py')); p5=importlib.util.module_from_spec(spec); spec.loader.exec_module(p5)
anchors=[
 ('A_existing_kappa0.5_gA0.3_mu0.5',dict(financing_mode='kappa',gA=0.3,approp_rate=0.5,mu_TM=0.5)),
 ('B_existing_tau0.5_gA0.3_mu0.5',dict(financing_mode='tax',gA=0.3,tau_K=0.5,mu_TM=0.5)),
 ('C_existing_tau0.5_theta0.5_gA0.3_mu0.5',dict(financing_mode='equity',gA=0.3,tau_K=0.5,theta=0.5,mu_TM=0.5)),
 ('B_corner_tau1_gA0.3_mu0.5',dict(financing_mode='tax',gA=0.3,tau_K=1.0,mu_TM=0.5)),
 ('C_corner_tau1_theta1_gA0.3_mu0.5',dict(financing_mode='equity',gA=0.3,tau_K=1.0,theta=1.0,mu_TM=0.5)),
 ('C_corner_tau0_theta1_gA0.3_mu0.5',dict(financing_mode='equity',gA=0.3,tau_K=0.0,theta=1.0,mu_TM=0.5)),
 ('A_low_mu0.3_gA0.3',dict(financing_mode='kappa',gA=0.3,approp_rate=0.5,mu_TM=0.3)),
 ('C_capexit_S1_tau0.5_theta0.5_gA0.3',dict(financing_mode='equity',gA=0.3,tau_K=0.5,theta=0.5,mu_TM=0.5,flight_tau=0.5,flight_theta=0.5,tax_capture_erosion=0.25,eta_theta=0.1)),
 ('C_exprop_moderate_tau0.5_theta0.5_gA0.3',dict(financing_mode='equity',gA=0.3,tau_K=0.5,theta=0.5,mu_TM=0.5,theta_max=0.5,gov_loss=0.25,eta_theta=0.2)),
]
arows=[]
for name,kw in anchors:
    r=p5.simulate_china(p5.ChinaParams(chi_endog=False,**kw))
    arows.append(dict(anchor=name,phase2_success=bool(r['phase2_success']),Omega_min=float(r['omega_min']),minC=float(r['minC']),ledger_gap_max=float(r['ledger_gap_max']),A_end_over_GDP=float(r['A_t_arr'][-1]/r['GDP'][-1]),theta_eff=float(r.get('theta_eff_arr',[np.nan])[-1]),params_json=json.dumps(kw,sort_keys=True)))
pd.DataFrame(arows).to_csv(os.path.join(OUT,'anchor_recomputation.csv'),index=False)

# ---- route summary
rs=[]
for (r,td),x in core_df.groupby(['route','transfer_design']):
    rs.append(dict(route=r,design=td,runs=len(x),success=int(x.phase2_success.sum()),success_rate=float(x.phase2_success.mean()),gate_omega=int((x.binding_gate=='omega').sum()),gate_econ=int((x.binding_gate=='econ').sum()),gate_none=int((x.binding_gate=='none').sum()),debt_crash_flag=int(x.debt_crash.sum()),social_crash_flag=int(x.social_crash.sum()),ledger_gap_max=float(x.ledger_gap_max.max()),omega_min_median=float(x.Omega_min.median()),minC_median=float(x.minC.median())))
rs_df=pd.DataFrame(rs); rs_df.to_csv(os.path.join(OUT,'route_summary.csv'),index=False)

# ---- corner summary (ideal core)
cs=[]
def rowcorner(route,g,tau,th,mu):
    x=core_df[(core_df.route==route)&(core_df.transfer_design=='existing')&(core_df.phi_max==0.65)&(core_df.gA==g)&(core_df.tau_K==tau)&(core_df.theta==th)&(core_df.mu_TM==mu)]
    if len(x)==0: return
    y=x.iloc[0]; cs.append(dict(route=route,gA=g,tau_K=tau,theta=th,mu_TM=mu,phase2_success=bool(y.phase2_success),Omega_min=float(y.Omega_min),minC=float(y.minC),A_end_over_GDP=float(y.A_end_over_GDP),binding_gate=y.binding_gate))
for g in [0.3,0.6]:
    rowcorner('B',g,1.0,0.0,0.5); rowcorner('C',g,1.0,1.0,0.5); rowcorner('C',g,0.0,1.0,0.5)
pd.DataFrame(cs).to_csv(os.path.join(OUT,'corner_summary.csv'),index=False)

# ---- constraint summary
def grp(df,cols):
    out=df.groupby(cols).agg(runs=('phase2_success','size'),success=('phase2_success','sum'),ledger_gap_max=('ledger_gap_max','max')).reset_index(); out['success_rate']=out.success/out.runs; return out
# capexit
cap=grp(pd.read_csv(os.path.join(BASE,'agents','con_capexit','outputs','constraint_grid.csv')),['scenario','route']); cap['constraint']='capexit'; cap['setting']=cap.scenario
exp=grp(pd.read_csv(os.path.join(BASE,'agents','con_expropriation','outputs','constraint_grid.csv')),['scenario','route']); exp['constraint']='expropriation'; exp['setting']=exp.scenario
deliv=grp(pd.read_csv(os.path.join(BASE,'agents','con_delivery','outputs','constraint_grid.csv')),['phase','route']); deliv['constraint']='delivery'; deliv['setting']=deliv.phase
fis=grp(pd.read_csv(os.path.join(BASE,'agents','con_fiscal','outputs','constraint_grid.csv')),['combo_label','route']); fis['constraint']='fiscal'; fis['setting']=fis.combo_label
tr=grp(pd.read_csv(os.path.join(BASE,'agents','con_transition','outputs','path_grid.csv')),['route']); tr['constraint']='transition'; tr['setting']='all_horizons'
cs_list=[]
for d,c,s in [(cap,'constraint','setting'),(exp,'constraint','setting'),(deliv,'constraint','setting'),(fis,'constraint','setting'),(tr,'constraint','setting')]:
    d=d.copy(); cs_list.append(d[['constraint','setting','route','runs','success','success_rate','ledger_gap_max']])
pd.concat(cs_list,ignore_index=True).to_csv(os.path.join(OUT,'constraint_summary.csv'),index=False)

# ---- transition speed
p=pd.read_csv(os.path.join(BASE,'agents','con_transition','outputs','path_grid.csv'))
tt=p.groupby(['route','transition_years']).agg(runs=('phase2_success','size'),success=('phase2_success','sum')).reset_index(); tt['success_rate']=tt.success/tt.runs; tt.to_csv(os.path.join(OUT,'transition_speed_summary.csv'),index=False)
# endpoint variants
if 'variant' in p.columns:
    vv=p[p.route=='C'].groupby('variant').agg(runs=('phase2_success','size'),success=('phase2_success','sum')).reset_index(); vv['success_rate']=vv.success/vv.runs; vv.to_csv(os.path.join(OUT,'transition_c_endpoint_summary.csv'),index=False)

# ---- legitimacy summary
lg=pd.read_csv(os.path.join(BASE,'agents','con_legitimacy','outputs','legit_grid.csv'))
ls=[]
for gate in ['L1_social_pass','L2_coverage_pass','L2b_adequacy_pass','L3_combined_pass','L4_pass_20','L4_pass_50']:
    ls.append(dict(gate=gate,pass_n=int(lg[gate].sum()),n=len(lg),pass_rate=float(lg[gate].mean())))
pd.DataFrame(ls).to_csv(os.path.join(OUT,'legitimacy_summary.csv'),index=False)

# ---- stacked stress summaries
ss=pd.read_csv(os.path.join(OUT,'stacked_stress_grid.csv'))
sss=ss.groupby(['scenario','route']).agg(runs=('phase2_success','size'),success=('phase2_success','sum'),omega_max=('Omega_min','max'),minC_max=('minC','max'),ledger_gap_max=('ledger_gap_max','max')).reset_index(); sss['success_rate']=sss.success/sss.runs; sss.to_csv(os.path.join(OUT,'stacked_stress_summary.csv'),index=False)
st=pd.read_csv(os.path.join(OUT,'stacked_transition_grid.csv'))
sts=st.groupby(['scenario','route','variant','years']).agg(runs=('phase2_success','size'),success=('phase2_success','sum'),omega_max=('Omega_min','max'),minC_max=('minC','max')).reset_index(); sts['success_rate']=sts.success/sts.runs; sts.to_csv(os.path.join(OUT,'stacked_transition_summary.csv'),index=False)

# ---- figures
plt.rcParams.update({'figure.dpi':140,'savefig.dpi':150,'font.size':9})
# fig1 B frontier + C heatmap
fig,axs=plt.subplots(1,2,figsize=(12,4.6))
b=core_df[(core_df.route=='B')&(core_df.transfer_design=='existing')&(core_df.gA==0.6)&(core_df.phi_max==0.65)]
for mu,c in [(0.5,'#1f77b4'),(0.8,'#d62728')]:
    x=b[b.mu_TM==mu].sort_values('tau_K'); axs[0].plot(x.tau_K,x.Omega_min,'o-',label=f'mu_TM={mu}',color=c)
axs[0].axhline(1.0,ls='--',c='k'); axs[0].set_title('B route: Omega_min vs tau_K (gA=.6, phi=.65)'); axs[0].set_xlabel('tau_K'); axs[0].set_ylabel('Omega_min'); axs[0].legend()
c=core_df[(core_df.route=='C')&(core_df.transfer_design=='existing')&(core_df.gA==0.6)&(core_df.mu_TM==0.5)&(core_df.phi_max==0.65)]
piv=c.pivot_table(index='theta',columns='tau_K',values='Omega_min',aggfunc='mean')
im=axs[1].imshow(piv.values,origin='lower',aspect='auto',cmap='viridis',vmin=0)
axs[1].set_xticks(range(len(piv.columns))); axs[1].set_xticklabels([f'{x:.2g}' for x in piv.columns]); axs[1].set_yticks(range(len(piv.index))); axs[1].set_yticklabels([f'{y:.2g}' for y in piv.index])
axs[1].set_title('C route: Omega_min (tau x theta, gA=.6, mu=.5)'); axs[1].set_xlabel('tau_K'); axs[1].set_ylabel('theta'); fig.colorbar(im,ax=axs[1],label='Omega_min')
fig.tight_layout(); fig.savefig(os.path.join(FIG,'fig1_core_frontier.png')); plt.close(fig)
# fig2 capexit pass rates
fig,ax=plt.subplots(figsize=(8.6,4.4))
capd=pd.read_csv(os.path.join(BASE,'agents','con_capexit','outputs','constraint_grid.csv'))
cp=capd.groupby(['scenario','route']).agg(n=('phase2_success','size'),s=('phase2_success','sum')).reset_index(); cp['rate']=cp.s/cp.n
scen=['S0_ideal','S1_mild','S2_strong','S3_severe']; routes=['A','B','C']; w=.25; x=np.arange(len(scen))
for i,r in enumerate(routes):
    vals=[cp[(cp.scenario==s)&(cp.route==r)].rate.iloc[0] if len(cp[(cp.scenario==s)&(cp.route==r)]) else 0 for s in scen]
    ax.bar(x+i*w,vals,w,label=r)
ax.set_xticks(x+w); ax.set_xticklabels(['S0 ideal','S1 mild','S2 strong','S3 severe']); ax.set_ylim(0,1); ax.set_ylabel('success rate'); ax.set_title('Capital flight / tax-base erosion: feasible rate by route and scenario'); ax.legend(); ax.grid(axis='y',alpha=.25); fig.tight_layout(); fig.savefig(os.path.join(FIG,'fig2_capexit_passrates.png')); plt.close(fig)
# fig3 corner Omega ideal vs capexit
fig,ax=plt.subplots(figsize=(8.2,4.4))
vals=[]; labs=[]; cols=[]
for lab,df,route,tau,th in [('B tau=1',capd,'B',1.0,0.0),('C tau=1,th=1',capd,'C',1.0,1.0),('C th=1,tau=0',capd,'C',0.0,1.0)]:
    for s in ['S0_ideal','S1_mild','S2_strong','S3_severe']:
        x=df[(df.route==route)&(df.gA==0.3)&(df.tau_K==tau)&(df.theta==th)&(df.scenario==s)&(df.mu_TM==0.5)]
        vals.append(float(x.Omega_min.iloc[0]) if len(x) else np.nan); labs.append(f'{lab}\n{s.replace("_"," ")}')
ax.bar(range(len(vals)),vals,color=['#2ca02c' if v>=1 else '#d62728' for v in vals]); ax.axhline(1,ls='--',c='k'); ax.set_xticks(range(len(vals))); ax.set_xticklabels(labs,rotation=75,fontsize=7); ax.set_ylabel('Omega_min'); ax.set_title('100% public claim corners under capital-flight scenarios (gA=.3, mu=.5)'); fig.tight_layout(); fig.savefig(os.path.join(FIG,'fig3_corner_vs_capexit.png')); plt.close(fig)
# fig4 transition speed
fig,ax=plt.subplots(figsize=(7.6,4.2)); tt2=tt.pivot(index='transition_years',columns='route',values='success_rate')
for r in tt2.columns: ax.plot(tt2.index,tt2[r],'o-',label=r)
ax.set_xlabel('phase-in years (1=shock)'); ax.set_ylabel('success rate'); ax.set_title('Transition speed vs phase2 success (ideal upper bound)'); ax.set_ylim(0,1.05); ax.legend(); ax.grid(alpha=.25); fig.tight_layout(); fig.savefig(os.path.join(FIG,'fig4_transition_speed.png')); plt.close(fig)
# fig5 stacked stress
fig,ax=plt.subplots(figsize=(8.0,4.2)); sss2=sss.pivot(index='scenario',columns='route',values='omega_max').reindex(['ideal','mild_stack','moderate_stack','severe_stack'])
sss2.plot(kind='bar',ax=ax); ax.axhline(1,ls='--',c='k'); ax.set_ylabel('max Omega_min'); ax.set_title('Joint stacked constraints: best Omega by scenario (B vs C)'); ax.tick_params(axis='x',rotation=0); ax.grid(axis='y',alpha=.25); fig.tight_layout(); fig.savefig(os.path.join(FIG,'fig5_stacked_stress.png')); plt.close(fig)
# fig6 constraint pass rate overview
fig,ax=plt.subplots(figsize=(10,4.4))
items=[('core A',audit_df[audit_df.route=='A'].rows_ref.iloc[0] if False else 540, 103,0),]
labels=[]; rates=[]
labels+=['A existing','B existing','C existing']; rates+=[85/270,184/594,550/990]
labels+=['capexit S1 B','capexit S1 C']; 
cb=capd[(capd.scenario=='S1_mild')].groupby('route').phase2_success.mean(); rates+=[float(cb.get('B',0)),float(cb.get('C',0))]
labels+=['exprop moderate C']; ed=pd.read_csv(os.path.join(BASE,'agents','con_expropriation','outputs','constraint_grid.csv')); rates+=[float(ed[(ed.scenario=='moderate')&(ed.route=='C')].phase2_success.mean())]
labels+=['delivery baseline C']; dd=pd.read_csv(os.path.join(BASE,'agents','con_delivery','outputs','constraint_grid.csv')); rates+=[float(dd[(dd.phase=='baseline')&(dd.route=='C')].phase2_success.mean())]
labels+=['fiscal baseline C']; fd=pd.read_csv(os.path.join(BASE,'agents','con_fiscal','outputs','constraint_grid.csv')); rates+=[float(fd[(fd.combo_label=='baseline')&(fd.route=='C')].phase2_success.mean())]
labels+=['legit L1','legit L2','legit L3']; rates+=[1.0,435/806,225/806]
ax.barh(range(len(labels)),rates,color='#4c78a8'); ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels,fontsize=8); ax.set_xlim(0,1.02); ax.set_xlabel('pass rate'); ax.set_title('P5 pass-rate snapshot: ideal vs constrained slices'); ax.grid(axis='x',alpha=.25); fig.tight_layout(); fig.savefig(os.path.join(FIG,'fig6_constraint_passrates.png')); plt.close(fig)

# key numbers json
kn=dict(core_rows=len(core_df),core_success=int(core_df.phase2_success.sum()),audit_mismatch=int(audit_df.mismatch_rows.sum()),audit_max_abs_diff=float(audit_df.max_abs_diff.max()),anchors=arows)
with open(os.path.join(OUT,'key_numbers.json'),'w') as f: json.dump(kn,f,indent=2,ensure_ascii=False)
print('built',OUT,'core',core_df.shape,'extra',extra.shape,'anchors',len(arows))

# -*- coding: utf-8 -*-
import os, glob, json
import pandas as pd, numpy as np
BASE='/home/user/p2_work/P5_work_20261222/phase2_20261223'
OUT=os.path.join(BASE,'results'); os.makedirs(OUT,exist_ok=True)
SCHEMA=list(pd.read_csv(os.path.join(BASE,'shared','phase2_zoo_schema.csv')).columns)
AGENTS=['p2_capital','p2_buyout','p2_global','p2_delivery','p2_politics']
frames=[]
for a in AGENTS:
    p=os.path.join(BASE,'agents',a,'outputs','zoo_rows.csv')
    d=pd.read_csv(p)
    assert list(d.columns)==SCHEMA, (a,list(d.columns))
    d['source_file']=f'agents/{a}/outputs/zoo_rows.csv'
    frames.append(d)
z=pd.concat(frames,ignore_index=True)
def ratio(r):
    a=r['agent']
    if a in ['p2_capital','p2_buyout']:
        try: return float(r['minC'])/0.30
        except: return np.nan
    if pd.notna(r.get('C_min_over_Cmin',np.nan)): return float(r['C_min_over_Cmin'])
    return np.nan
z['consumption_floor_ratio']=z.apply(ratio,axis=1)
z.to_csv(os.path.join(OUT,'Phase2_model_zoo_summary.csv'),index=False)

def b(s): return s.astype(str).str.lower().eq('true')
for c in ['viable','phase2_success']: z[c+'_b']=b(z[c])
# compact by group
def top_gate(s):
    s=s.dropna().astype(str)
    s=s[s!='']
    return s.value_counts().index[0] if len(s) else ''
rows=[]
for key,g in z.groupby(['agent','model','calibration','route','terminal'],dropna=False):
    rows.append(dict(agent=key[0],model=key[1],calibration=key[2],route=key[3],terminal=key[4],
        n=len(g),n_viable=int(g.viable_b.sum()),n_phase2_success=int(g.phase2_success_b.sum()),
        viable_rate=g.viable_b.mean(),success_rate=g.phase2_success_b.mean(),
        Omega_min_median=g.Omega_min.median(),consumption_floor_ratio_median=g.consumption_floor_ratio.median(),
        A_end_over_GDP_median=g.A_end_over_GDP.median(),K_end_over_GDP_median=g.K_end_over_GDP.median(),
        I_end_over_GDP_median=g.I_end_over_GDP.median(),Y_end_index_median=g.Y_end_index.median(),
        debt_end_over_GDP_median=g.debt_end_over_GDP.median(),inflation_max_median=g.inflation_max.median(),
        governance_cost_median=g.governance_cost.median(),q_effective_median=g.q_effective.median(),
        tax_base_over_GDP_median=g.tax_base_over_GDP.median(),coverage_end_median=g.coverage_end.median(),
        top_binding_gate=top_gate(g.binding_gate)))
pd.DataFrame(rows).to_csv(os.path.join(OUT,'Phase2_model_zoo_compact.csv'),index=False)

# full-grid counts
fg=[]
for a in AGENTS:
    d=pd.read_csv(os.path.join(BASE,'agents',a,'outputs','model_grid.csv'))
    d['viable_b']=b(d.viable); d['succ_b']=b(d.phase2_success)
    for cal,g in d.groupby('calibration',dropna=False):
        fg.append(dict(agent=a,model=str(d.model.iloc[0]) if 'model' in d else a,calibration=cal,n=len(g),viable=int(g.viable_b.sum()),phase2_success=int(g.succ_b.sum()),
            viable_rate=g.viable_b.mean(),success_rate=g.succ_b.mean(),
            top_binding_gate=top_gate(g.binding_gate) if 'binding_gate' in g else ''))
    fg.append(dict(agent=a,model=str(d.model.iloc[0]) if 'model' in d else a,calibration='ALL',n=len(d),viable=int(d.viable_b.sum()),phase2_success=int(d.succ_b.sum()),viable_rate=d.viable_b.mean(),success_rate=d.succ_b.mean(),top_binding_gate=top_gate(d.binding_gate) if 'binding_gate' in d else ''))
pd.DataFrame(fg).to_csv(os.path.join(OUT,'Phase2_fullgrid_counts.csv'),index=False)

# curated terminal comparison
rows=[]
def add(agent, model, calibration, terminal, route, scenario, d, note=''):
    r=d.iloc[0]
    if 'consumption_floor_ratio' in d.columns:
        cfr=r.consumption_floor_ratio
    elif agent in ['p2_capital','p2_buyout']:
        cfr=float(r.minC)/0.30
    else:
        cfr=r.C_min_over_Cmin
    rows.append(dict(agent=agent,model=model,calibration=calibration,terminal=terminal,route=route,scenario=scenario,
        tau_K=r.tau_K,theta=r.theta,Omega_min=r.Omega_min,consumption_floor_ratio=cfr,
        A_end_over_GDP=r.A_end_over_GDP,K_end_over_GDP=r.K_end_over_GDP,I_end_over_GDP=r.I_end_over_GDP,
        Y_end_index=r.Y_end_index,debt_end_over_GDP=r.debt_end_over_GDP,governance_cost=r.governance_cost,
        q_effective=r.q_effective,tax_base_over_GDP=r.tax_base_over_GDP,viable=r.viable,phase2_success=r.phase2_success,
        binding_gate=str(r.binding_gate),source_file=(r.source_file if 'source_file' in d.columns else 'agents/%s/outputs/model_grid.csv'%agent),notes=note))
# capital
d=pd.read_csv(os.path.join(BASE,'agents/p2_capital/outputs/zoo_rows.csv'))
for cal in ['low','base','high']:
    for term,tau,th in [('T_tax',1,0),('T_equity',0,1),('T_mixed',.5,.5),('T_dual',1,1)]:
        q=d[(d.calibration==cal)&(d.gA==.3)&(d.terminal==term)&(d.tau_K==tau)&(d.theta==th)]
        if len(q):
            q=q.copy(); q['consumption_floor_ratio']=q.minC/0.30
            add('p2_capital','endogenous_capital_v1',cal,term,q.iloc[0].route,q.iloc[0].scenario,q,f'gA=.30; {term} canonical')
    q=d[(d.calibration==cal)&(d.gA==.3)&(d.terminal=='T_buyout')]
    if len(q):
        q=q.copy(); q['consumption_floor_ratio']=q.minC/0.30
        add('p2_capital','endogenous_capital_v1',cal,'T_buyout',q.iloc[0].route,q.iloc[0].scenario,q,'gA=.30; D route 10y ramp mapping')
# buyout steady
d=pd.read_csv(os.path.join(BASE,'agents/p2_buyout/outputs/zoo_rows.csv'))
for cal in ['low','base','high']:
    for term,tau,th in [('T_tax',1,0),('T_equity',0,1),('T_mixed',.35,.5),('T_dual',1,1)]:
        q=d[(d.calibration==cal)&(d.gA==.3)&(d.terminal==term)&(d.route.isin(['B','C']))]
        if len(q):
            q=q.copy(); q['consumption_floor_ratio']=q.minC/0.30
            add('p2_buyout','buyout_v1',cal,term,q.iloc[0].route,q.iloc[0].scenario,q,f'gA=.30; steady {term}')
# buyout D low median of viable gA=.3 (representative row closest to median minC)
q=d[(d.route=='D')&(d.viable.astype(str).str.lower()=='true')&(d.calibration=='low')&(d.gA==.3)]
if len(q):
    idx=(q.minC-q.minC.median()).abs().idxmin(); r=d.loc[[idx]].copy(); r['consumption_floor_ratio']=r.minC/0.30
    add('p2_buyout','buyout_v1','low','T_buyout',r.iloc[0].route,r.iloc[0].scenario,r,'low; median viable gA=.30 D path')
# global
d=pd.read_csv(os.path.join(BASE,'agents/p2_global/outputs/model_grid.csv'))
d['consumption_floor_ratio']=d['C_min_over_Cmin']
for inst in ['unilateral','coordination','capital_control']:
    for term,tau,th in [('T_tax',1,0),('T_equity',0,1),('T_mixed',.5,.5),('T_dual',1,1)]:
        q=d[(d.scenario==inst)&(d.calibration=='base')&(d.gA==.3)&(d.m==.6)&(d.tau_K==tau)&(d.theta==th)]
        if len(q):
            q=q.copy(); q['source_file']='agents/p2_global/outputs/model_grid.csv'
            add('p2_global','soe_two_region_v1','base',term,q.iloc[0].route,inst,q,f'{inst}; m=.60; gA=.30')
# politics zoo
d=pd.read_csv(os.path.join(BASE,'agents/p2_politics/outputs/zoo_rows.csv'))
d['consumption_floor_ratio']=d['C_min_over_Cmin']; d['source_file']='agents/p2_politics/outputs/zoo_rows.csv'
for i,r in d.iterrows():
    add('p2_politics','politics_transition_v1',r.calibration,str(r.terminal),r.route,str(r.scenario),d.loc[[i]],str(r.notes)[:80])
pd.DataFrame(rows).to_csv(os.path.join(OUT,'Phase2_terminal_comparison.csv'),index=False)
print('zoo rows',len(z),'compact rows',len(rows),'terminal rows',len(rows))
print('fullgrid counts saved')

# Canonical layer (minC_ratio, claim_eff, T_dual -> accounting limit) is built on
# top of the two tables above, so the whole Phase 2 summary is one command.
import subprocess, sys
subprocess.run([sys.executable, os.path.join(BASE,'scripts','build_canonical_evaluation.py')], check=True)

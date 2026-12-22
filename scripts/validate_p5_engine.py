# -*- coding: utf-8 -*-
"""Validate P5 engine: P4 parity, de-work identities, ledger closure, smoke grid."""
import csv, importlib.util, os, sys
import numpy as np
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
p5=load('p5',os.path.join(BASE,'engine','china_macro_model_p5.py'))
p4=load('p4',os.path.join(BASE,'baseline','P4_replication_snapshot','china_macro_model_p4.py'))
log=[]
def out(s):
    print(s); log.append(s)
# 1 parity
kw=dict(tau=0.15,chi_endog=False,sCap=0.12,trans_share=0.5,ration_finance=True,approp_rate=0.5,financing_mode='kappa')
r5=p5.simulate_china(p5.ChinaParams(**kw))
r4=p4.simulate_china(p4.ChinaParams(tau=0.15,chi_endog=False,sCap=0.12,trans_share=0.5,ration_finance=True,approp_rate=0.5))
worst=0.0
for k in ['GDP','C','TM','ES','EW','B_gov','A_avail_arr','Omega_arr','unfin_gap']:
    d=float(np.max(np.abs(np.asarray(r5[k])-np.asarray(r4[k])))); worst=max(worst,d)
out(f'PARITY kappa sCap=.12 ts=.5: max_abs_diff={worst:.3e} phase2 p5={r5["phase2_success"]} p4={r4["phase2_success"]}')
assert worst < 1e-10
# 2 dework identities
rd=p5.simulate_china(p5.ChinaParams(chi_endog=False,gA=0.3,financing_mode='tax',tau_K=0.5))
assert np.max(np.abs(rd['ES']))==0 and np.max(np.abs(rd['EW']))==0
assert np.max(np.abs((rd['B_net_arr']-rd['TM'])[1:]))<1e-10
out(f'DEWORK ES_max={np.max(np.abs(rd["ES"])):.1e} EW_max={np.max(np.abs(rd["EW"])):.1e} ledger_gap={rd["ledger_gap_max"]:.2e}')
# 3 smoke grid
rows=[]
for mode in ['kappa','tax','equity']:
    for g in [0.10,0.30,0.60,1.00]:
        if mode=='kappa': pars={'approp_rate':0.50}
        elif mode=='tax': pars={'tau_K':0.50}
        else: pars={'tau_K':0.50,'theta':0.50}
        r=p5.simulate_china(p5.ChinaParams(chi_endog=False,gA=g,financing_mode=mode,**pars))
        rows.append(dict(mode=mode,gA=g,tau_K=r['tau_K'],theta=r['theta'],phase2_success=r['phase2_success'],
                         minC=round(r['minC'],4),omega_min=round(r['omega_min'],4),ledger_gap_max=r['ledger_gap_max'],
                         A_end=round(float(r['A_t_arr'][-1]),4),GDP_end=round(float(r['GDP'][-1]),4),
                         binding=('omega' if r['omega_min']<1 else 'econ' if r['minC']<r['Cmin'] else 'debt' if r['debt_crash'] else 'social' if r['social_crash'] else 'none')))
with open(os.path.join(BASE,'shared','p5_smoke_grid.csv'),'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
for r in rows: out(str(r))
# 4 corners
for kw2 in [dict(financing_mode='tax',tau_K=1.0),dict(financing_mode='equity',tau_K=1.0,theta=1.0),dict(financing_mode='equity',tau_K=0.0,theta=1.0)]:
    r=p5.simulate_china(p5.ChinaParams(chi_endog=False,gA=0.3,**kw2))
    out(f'CORNER {kw2}: success={r["phase2_success"]} minC={r["minC"]:.4f} Om={r["omega_min"]:.4f} ledger={r["ledger_gap_max"]:.2e} gdp_end={r["GDP"][-1]:.2f}')
open(os.path.join(BASE,'logs','p5_engine_validation.txt'),'w').write('\n'.join(log)+'\n')

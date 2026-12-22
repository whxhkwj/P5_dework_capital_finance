# -*- coding: utf-8 -*-
"""Organizer compact stacked-constraint transition probe (B/C; mild/moderate stack)."""
import importlib.util, os, csv, itertools, copy, numpy as np
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec=importlib.util.spec_from_file_location('p5',os.path.join(BASE,'engine','china_macro_model_p5.py')); p5=importlib.util.module_from_spec(spec); spec.loader.exec_module(p5)
T=80
def lin(v0,v1,years):
    return v0+(v1-v0)*np.clip(np.arange(T)/float(years),0,1)
scenarios={
 'mild_stack':dict(flight_tau=0.5,flight_theta=0.5,tax_capture_erosion=0.25,eta_theta=0.1,gov_loss=0.1,theta_max=0.75),
 'moderate_stack':dict(flight_tau=1.0,flight_theta=1.0,tax_capture_erosion=0.5,eta_theta=0.2,gov_loss=0.25,theta_max=0.5),
}
rows=[]
for sc,sd in scenarios.items():
  for gA,years in itertools.product([0.145,0.3,0.6],[1,5,10,20,30]):
    # B tax tau .15->1
    for mu in [0.5,0.8]:
      kw=dict(T=T,chi_endog=False,ration_finance=True,transfer_design='existing',phi_max=.65,phi_base=.15,resp=.5,eta=.4,dCap=.73,B_gov0=.685,land0=.036,gA=gA,mu_TM=mu,financing_mode='tax',theta=0.0,tau_K=.15,tau_K_path=lin(.15,1.0,years),sCap_path=lin(.12,0.0,years),trans_share_path=lin(.5,1.0,years),**sd)
      r=p5.simulate_china(p5.ChinaParams(**kw))
      rows.append(dict(scenario=sc,route='B',variant='tau1',gA=gA,mu_TM=mu,years=years,phase2_success=r['phase2_success'],Omega_min=r['omega_min'],minC=r['minC'],ledger_gap_max=r['ledger_gap_max'],debt_crash=r['debt_crash'],social_crash=r['social_crash'],A_end_over_GDP=float(r['A_t_arr'][-1]/r['GDP'][-1]),binding_gate=('omega' if r['omega_min']<1 else 'econ' if r['minC']<r['Cmin'] else 'debt' if r['debt_crash'] else 'social' if r['social_crash'] else 'none')))
    # C variants
    for var in ['tau1_theta0','theta1_tau15','mixed']:
      mu=.5
      kw=dict(T=T,chi_endog=False,ration_finance=True,transfer_design='existing',phi_max=.65,phi_base=.15,resp=.5,eta=.4,dCap=.73,B_gov0=.685,land0=.036,gA=gA,mu_TM=mu,financing_mode='equity',sCap_path=lin(.12,0.0,years),trans_share_path=lin(.5,1.0,years),**sd)
      if var=='tau1_theta0':
        kw.update(tau_K=.15,tau_K_path=lin(.15,1.0,years),theta=0.0,theta_path=np.zeros(T))
      elif var=='theta1_tau15':
        kw.update(tau_K=.15,tau_K_path=np.full(T,.15),theta=0.0,theta_path=lin(0.0,1.0,years))
      else:
        kw.update(tau_K=.15,tau_K_path=lin(.15,.5,years),theta=0.0,theta_path=lin(0.0,1.0,years))
      r=p5.simulate_china(p5.ChinaParams(**kw))
      rows.append(dict(scenario=sc,route='C',variant=var,gA=gA,mu_TM=mu,years=years,phase2_success=r['phase2_success'],Omega_min=r['omega_min'],minC=r['minC'],ledger_gap_max=r['ledger_gap_max'],debt_crash=r['debt_crash'],social_crash=r['social_crash'],A_end_over_GDP=float(r['A_t_arr'][-1]/r['GDP'][-1]),binding_gate=('omega' if r['omega_min']<1 else 'econ' if r['minC']<r['Cmin'] else 'debt' if r['debt_crash'] else 'social' if r['social_crash'] else 'none')))
OUT=os.path.join(BASE,'results','P5_panorama','stacked_transition_grid.csv')
with open(OUT,'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print('wrote',OUT,len(rows))
import pandas as pd
df=pd.DataFrame(rows)
print(df.groupby(['scenario','route','variant','years']).agg(n=('phase2_success','size'),succ=('phase2_success','sum'),om_max=('Omega_min','max'),minC_max=('minC','max')).to_string())

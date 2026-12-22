# -*- coding: utf-8 -*-
"""Organizer-only compact stacked stress test (A/B/C) to check joint constraints."""
import importlib.util, os, csv, itertools, hashlib
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec=importlib.util.spec_from_file_location('p5',os.path.join(BASE,'engine','china_macro_model_p5.py')); p5=importlib.util.module_from_spec(spec); spec.loader.exec_module(p5)
OUT=os.path.join(BASE,'results','P5_panorama','stacked_stress_grid.csv')
scenarios={
 'ideal':dict(flight_tau=0,flight_theta=0,tax_capture_erosion=0,eta_theta=0,gov_loss=0,theta_max=1.0),
 'mild_stack':dict(flight_tau=0.5,flight_theta=0.5,tax_capture_erosion=0.25,eta_theta=0.1,gov_loss=0.1,theta_max=0.75),
 'moderate_stack':dict(flight_tau=1.0,flight_theta=1.0,tax_capture_erosion=0.5,eta_theta=0.2,gov_loss=0.25,theta_max=0.5),
 'severe_stack':dict(flight_tau=1.5,flight_theta=1.5,tax_capture_erosion=0.75,eta_theta=0.3,gov_loss=0.4,theta_max=0.25),
}
rows=[]
for sc,sd in scenarios.items():
    # B tax
    for gA,tau,mu in itertools.product([0.145,0.3,0.6],[0.5,0.75,1.0],[0.5,0.8]):
        r=p5.simulate_china(p5.ChinaParams(chi_endog=False,financing_mode='tax',gA=gA,tau_K=tau,mu_TM=mu,**sd))
        rows.append(dict(scenario=sc,route='B',gA=gA,tau_K=tau,theta=0.0,mu_TM=mu,theta_eff=r.get('theta_eff_arr',[0])[-1],phase2_success=r['phase2_success'],Omega_min=r['omega_min'],minC=r['minC'],binding_gate=('omega' if r['omega_min']<1 else 'econ' if r['minC']<r['Cmin'] else 'debt' if r['debt_crash'] else 'social' if r['social_crash'] else 'none'),debt_crash=r['debt_crash'],social_crash=r['social_crash'],ledger_gap_max=r['ledger_gap_max'],A_end_over_GDP=float(r['A_t_arr'][-1]/r['GDP'][-1])))
    # C equity
    for gA,tau,th,mu in itertools.product([0.145,0.3,0.6],[0.15,0.5,0.75,1.0],[0.0,0.5,0.75,1.0],[0.5,0.8]):
        r=p5.simulate_china(p5.ChinaParams(chi_endog=False,financing_mode='equity',gA=gA,tau_K=tau,theta=th,mu_TM=mu,**sd))
        rows.append(dict(scenario=sc,route='C',gA=gA,tau_K=tau,theta=th,mu_TM=mu,theta_eff=float(r['theta_eff_arr'][-1]),phase2_success=r['phase2_success'],Omega_min=r['omega_min'],minC=r['minC'],binding_gate=('omega' if r['omega_min']<1 else 'econ' if r['minC']<r['Cmin'] else 'debt' if r['debt_crash'] else 'social' if r['social_crash'] else 'none'),debt_crash=r['debt_crash'],social_crash=r['social_crash'],ledger_gap_max=r['ledger_gap_max'],A_end_over_GDP=float(r['A_t_arr'][-1]/r['GDP'][-1])))
with open(OUT,'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print('wrote',OUT,len(rows))
import pandas as pd
df=pd.DataFrame(rows)
print(df.groupby(['scenario','route']).agg(n=('phase2_success','size'),succ=('phase2_success','sum'),om_max=('Omega_min','max'),minC_max=('minC','max'),ledger_max=('ledger_gap_max','max')).to_string())

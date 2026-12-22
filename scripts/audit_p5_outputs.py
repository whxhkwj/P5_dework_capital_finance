# -*- coding: utf-8 -*-
"""Audit P5 agent output dirs: required files, row counts, ledger gaps, key failure counts."""
import csv, json, os, glob
BASE='/home/user/p2_work/P5_work_20261222'
AGENTS=['main_1','main_2','main_3','con_capexit','con_expropriation','con_delivery','con_fiscal','con_transition','con_legitimacy']
for a in AGENTS:
    d=os.path.join(BASE,'agents',a)
    print('\n===',a,'===')
    for rel in ['report.md','params.json','SHA256SUMS.txt','logs/run.log']:
        p=os.path.join(d,rel); print(('OK  ' if os.path.exists(p) else 'MISS'),rel)
    csvs=sorted(glob.glob(os.path.join(d,'outputs','*.csv')))
    for p in csvs:
        try:
            with open(p,newline='') as f: rows=list(csv.DictReader(f))
            n=len(rows)
            led=sum(1 for r in rows if 'ledger_gap_max' in r and r['ledger_gap_max'] not in ('','nan') and float(r['ledger_gap_max'])>1e-8)
            succ=sum(1 for r in rows if str(r.get('phase2_success','')).lower()=='true')
            print(f'CSV {os.path.basename(p)}: rows={n} success={succ} ledger_bad={led}')
        except Exception as e: print('CSV ERR',p,e)
    figs=sorted(glob.glob(os.path.join(d,'figs','*')))
    print('figs',len(figs), [os.path.basename(x) for x in figs[:6]])

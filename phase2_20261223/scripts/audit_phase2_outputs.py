# -*- coding: utf-8 -*-
import os, glob, pandas as pd
BASE='/home/user/p2_work/P5_work_20261222/phase2_20261223'
AGENTS=['p2_capital','p2_buyout','p2_global','p2_delivery','p2_politics']
SCHEMA=list(pd.read_csv(os.path.join(BASE,'shared','phase2_zoo_schema.csv')).columns)
for a in AGENTS:
    d=os.path.join(BASE,'agents',a); print('\n===',a,'===')
    for rel in ['report.md','params.json','SHA256SUMS.txt','logs/run.log','outputs/zoo_rows.csv','outputs/model_grid.csv','outputs/paths.csv','outputs/failures.csv']:
        p=os.path.join(d,rel); print(('OK  ' if os.path.exists(p) else 'MISS'),rel)
    p=os.path.join(d,'outputs','zoo_rows.csv')
    if os.path.exists(p):
        df=pd.read_csv(p); miss=[c for c in SCHEMA if c not in df.columns]; extra=[c for c in df.columns if c not in SCHEMA]
        print('zoo rows',len(df),'cols',len(df.columns),'missing',miss,'extra',extra)
        if 'ledger_gap_max' in df:
            v=pd.to_numeric(df.ledger_gap_max,errors='coerce'); print('ledger>1e-8',int((v>1e-8).sum()),'max',v.max())
        if 'viable' in df: print('viable true',int(df.viable.astype(str).str.lower().eq('true').sum()))
        if 'phase2_success' in df: print('phase2 true',int(df.phase2_success.astype(str).str.lower().eq('true').sum()))
    figs=glob.glob(os.path.join(d,'figs','*.png')); print('figs',len(figs))

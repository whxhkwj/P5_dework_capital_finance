import sys, os, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'engine'))
import china_macro_model_p5 as M

# parity
ok = M.test_parity()
print('parity', ok)

def run(mode, **kw):
    p = M.ChinaParams(chi_endog=False, sCap=0.0, trans_share=1.0,
                      ration_finance=True, T=80, financing_mode=mode, **kw)
    r = M.simulate_china(p)
    print(mode, 'gA=', kw.get('gA'), 'tau=', kw.get('tau_K', kw.get('tau')),
          'theta=', kw.get('theta'), 'kappa=', kw.get('approp_rate'),
          'success=', r['phase2_success'], 'Omega_min=', round(r['omega_min'],4),
          'minC=', round(r['minC'],4), 'debt=', r['debt_crash'], 'social=', r['social_crash'],
          'ledger=', r['ledger_gap_max'], 'A/GDP=', round(r['A_t_arr'][-1]/r['GDP'][-1],4),
          'B/GDP=', round(r['B_gov'][-1]/r['GDP'][-1],4))
    return r

run('kappa', gA=0.30, approp_rate=0.50, mu_TM=0.50, phi_max=0.65)
run('tax', gA=0.30, tau_K=0.50, mu_TM=0.50, phi_max=0.65)
run('equity', gA=0.30, tau_K=0.50, theta=0.50, mu_TM=0.50, phi_max=0.65)
run('equity', gA=0.30, tau_K=1.0, theta=1.0, mu_TM=0.50, phi_max=0.65)

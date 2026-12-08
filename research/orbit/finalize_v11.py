"""Orbit v1.1 (Dec 7 2026, user decision): candidates = S&P 500 chip stocks (SEC codes 3674/3559/3825/3827)
PLUS the big foreign chip makers listed in the US: TSM, ASML, ARM (revenue from 20-F, see additions/foreign_chips.py).
Run after orbit.py and additions/foreign_chips.py. Writes the official selections, equity, today's list and summary."""
import sys, runpy, pandas as pd
sys.path.insert(0,'/mnt/project-files/orbit')
ns=runpy.run_path('/mnt/project-files/orbit/additions/foreign_chips.py')   # builds FU2 and patches membership
O=ns['O']; U=ns['U']; _orig=ns['_orig']; FU2=ns['FU2']; T=ns['T']; FOREIGN=ns['FOREIGN']
U.members_on=lambda d: _orig(d)+FOREIGN
sel,ranks=O.selections(FU2,T+FOREIGN,'g_annual'); s,e=O.run(sel)
pd.to_pickle(sel,'/tmp/claude-0/orbit_sel_v11.pkl')
E=(1+s).cumprod(); E.rename('equity').to_csv(O.OUT/'orbit_equity.csv')
ranks.rename(columns={'rev_growth':'revenue_growth'}).to_csv(O.OUT/'monthly_rankings.csv',index=False)
last=max(sel); r=ranks[ranks.date==last.date()].sort_values('rev_growth',ascending=False); r.to_csv(O.OUT/'orbit_list_today.csv',index=False)
m=O.metrics(s,e); print('ORBIT v1.1', {k:round(v,1) for k,v in m.items()}, '$1,000 ->', round(1000*E.iloc[-1]))
yr=E.groupby(E.index.year).last(); print((100*(yr/yr.shift(1).fillna(1)-1)).round(1).to_dict())
print('today:', sel[last], 'gear', O.gear().iloc[-1])

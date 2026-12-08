"""Final Orbit = annual revenue-growth ranking (the parked Dec 3 rule, with the 'same 10-K twice' quirk fixed).
Saves selections, candidate pools, monthly rankings, equity curve and today's list. Also reports the TTM variant."""
import sys; sys.path.insert(0,'/mnt/project-files/orbit')
import orbit as O, pandas as pd, numpy as np
FU=pd.read_pickle('/tmp/claude-0/orbit_fund.pkl'); T=sorted(FU.t.unique())
out={}
for col,lab in [('g_annual','Orbit (annual revenue growth)'),('g_ttm','Variant: quarterly (TTM) revenue growth')]:
    sel,ranks=O.selections(FU,T,col)
    s,e=O.run(sel); sa,ea=O.run(sel,use_gear=False)
    out[lab]=O.metrics(s,e); out[lab+', no gear']=O.metrics(sa,ea)
    if col=='g_annual':
        pd.to_pickle(sel,'/tmp/claude-0/orbit_sel_final.pkl')
        pool={pd.Timestamp(d):list(g.t) for d,g in ranks.groupby('date')}; pd.to_pickle(pool,'/tmp/claude-0/orbit_pool.pkl')
        ranks.rename(columns={'rev_growth':'revenue_growth'}).to_csv(O.OUT/'monthly_rankings.csv',index=False)
        E=(1+s).cumprod(); E.rename('equity').to_csv(O.OUT/'orbit_equity.csv')
        yr=E.groupby(E.index.year).last(); yr=100*(yr/yr.shift(1).fillna(1)-1); print('Orbit by year:',yr.round(1).to_dict())
        print('$1,000 ->', round(1000*E.iloc[-1]))
        last=max(sel); r=ranks[ranks.date==last.date()].sort_values('rev_growth',ascending=False); print(r.to_string(index=False))
        r.to_csv(O.OUT/'orbit_list_today.csv',index=False)
        g=O.gear(); print('gear Dec 4:', g.iloc[-1], ' last 10 days:', g.iloc[-10:].round(2).tolist())
spy=O.px('SPY').close.loc['2011-12-30':]; s_=spy.pct_change().dropna(); out['Hold SPY']=O.metrics(s_.loc['2012-01-01':])
soxx=O.px('SOXX').close.loc['2011-12-30':]; s_=soxx.pct_change().dropna(); out['Hold SOXX']=O.metrics(s_.loc['2012-01-01':])
qqq=O.px('QQQ').close.loc['2011-12-30':]; s_=qqq.pct_change().dropna(); out['Hold QQQ']=O.metrics(s_.loc['2012-01-01':])
R=pd.DataFrame(out).T.round(1); print(R.to_string()); R.to_csv(O.OUT/'orbit_summary.csv')

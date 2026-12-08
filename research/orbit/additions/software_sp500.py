"""Orbit-style test on S&P 500 software & internet stocks (point-in-time, no survivorship bias):
candidates = S&P 500 members with SEC code 7370-7379 (software, internet, IT services), mcap >= $1B, 1y prices;
rank by annual revenue growth; hold top half, equal weight, monthly; Gravity gear; 0.1% costs.
Also: one combined pool of chips + software."""
import sys, json, pathlib, pandas as pd, numpy as np
sys.path.insert(0,'/mnt/project-files/orbit'); sys.path.insert(0,'/mnt/project-files/gravity/l2')
import orbit as O, universe as U, revenue as RV, fundamentals as F
L2=pathlib.Path('/tmp/claude-0/l2')
ts=sorted({U.data_ticker(t,d) for d,tt in U.membership() for t in tt})
SW=[t for t in ts if 7370<=O.sic(t)<=7379 and O.px(t) is not None and (L2/'sec'/f'{t}_facts.csv').exists()]
print(len(SW),'software/internet names ever in S&P 500')
dates=[pd.Timestamp(d) for d in O.month_ends()]
rows=[]
FUall=pd.read_pickle(L2/'fund.pkl')[['date','t','mcap']].rename(columns={'date':'me'})
for t in SW:
    try: g=RV.growth_series(t,dates)
    except Exception as e: print('skip',t,e); continue
    g['me']=g.date+pd.offsets.MonthEnd(0); rows.append(g)
G=pd.concat(rows).merge(FUall,on=['me','t'],how='left')
# mcap for Dec 2026 month-end not in fund.pkl: carry forward the last known value
G=G.sort_values(['t','me']); G['mcap']=G.groupby('t').mcap.ffill()
G.to_pickle('/tmp/claude-0/sw_fund.pkl')
FUc=pd.read_pickle('/tmp/claude-0/orbit_fund.pkl'); T=sorted(FUc.t.unique())
both=pd.concat([FUc[['me','t','mcap','g_annual']],G[['me','t','mcap','g_annual']]],ignore_index=True)
out={}
selO=pd.read_pickle('/tmp/claude-0/orbit_sel_final.pkl'); s,e=O.run(selO); out['Orbit (chips)']=O.metrics(s,e); S={'Orbit (chips)':s}
selS,rS=O.selections(G,SW,'g_annual'); s1,e1=O.run(selS); out['Software, top half + gear']=O.metrics(s1,e1); S['sw']=s1
sa,ea=O.run(selS,use_gear=False); out['Software, top half, no gear']=O.metrics(sa,ea)
allS={d:[t for t in rS[rS.date==d.date()].t] for d in selS}; s3,e3=O.run(allS); out['Software, all (equal weight) + gear']=O.metrics(s3,e3)
selB,rB=O.selections(both,T+SW,'g_annual'); s2,e2=O.run(selB); out['Chips + software in one ranking + gear']=O.metrics(s2,e2); S['both']=s2
mix=0.5*s+0.5*s1; out['50% Orbit + 50% software Orbit']=O.metrics(mix)
R=pd.DataFrame(out).T.round(1); print(R.to_string()); R.to_csv('/mnt/project-files/orbit/additions/software_sp500_results.csv')
for nm,(a,b) in {'2012-19':('2012','2019'),'2020-26':('2020','2026')}.items():
    f=lambda x: round(100*((1+x.loc[a:b]).prod()**(252/len(x.loc[a:b]))-1),1)
    print(nm,{k:f(v) for k,v in S.items()}, 'mix', f(mix))
print('avg names held (software):', np.mean([len(v) for v in selS.values()]), ' pool:', np.mean([len(v) for v in allS.values()]))
last=max(selS); print('software list today:', selS[last])
print(rS[rS.date==last.date()].sort_values('rev_growth',ascending=False).head(12).to_string(index=False))

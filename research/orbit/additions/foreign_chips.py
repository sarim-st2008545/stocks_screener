"""Orbit + big foreign chip makers listed in the US (TSM, ASML, ARM).
Revenue: annual, local currency, from SEC 20-F XBRL (ASML 2010+, TSM 2015+, ARM 2022+), usable from the 20-F filing date.
Gaps filled from company annual reports: TSM FY2010-14 (assumed known Apr 30 of the next year) and TSM FY2025
(NT$3,809.05B, 20-F filed Apr 16 2026; not yet in SEC XBRL). They join the candidate pool whenever they have
1+ year of US prices (ARM from Sep 2024). Everything else is Orbit unchanged."""
import sys, json, pathlib, pandas as pd, numpy as np, yfinance as yf
sys.path.insert(0,'/mnt/project-files/orbit'); sys.path.insert(0,'/mnt/project-files/gravity/l2')
import orbit as O, universe as U
L2=pathlib.Path('/tmp/claude-0/l2')
FOREIGN=['TSM','ASML','ARM']
df=yf.download(FOREIGN,start='2008-01-01',end='2026-12-08',auto_adjust=True,group_by='ticker',progress=False)
for t in FOREIGN:
    d=df[t].dropna(how='all'); d.columns=[c.lower() for c in d.columns]; d.to_csv(L2/'prices'/f'{t}.csv')
O.px.cache_clear()
spec={'TSM':('ifrs-full',['Revenue'],'TWD'),'ASML':('us-gaap',['RevenueFromContractWithCustomerExcludingAssessedTax','SalesRevenueNet','Revenues'],'EUR'),
      'ARM':('us-gaap',['RevenueFromContractWithCustomerExcludingAssessedTax'],'USD')}
ann={}
for t,(tax,tags,u) in spec.items():
    r=json.load(open(f'/tmp/claude-0/{t}_cf.json')); rows=[]
    for tg in tags:
        for x in r['facts'][tax].get(tg,{}).get('units',{}).get(u,[]):
            if x.get('start') and (pd.Timestamp(x['end'])-pd.Timestamp(x['start'])).days>350: rows.append((pd.Timestamp(x['end']),x['val'],pd.Timestamp(x['filed'])))
    ann[t]=pd.DataFrame(rows,columns=['end','val','filed'])
extra=[('2010-12-31',419.538e9,'2011-04-30'),('2011-12-31',427.081e9,'2012-04-30'),('2012-12-31',506.745e9,'2013-04-30'),
       ('2013-12-31',597.024e9,'2014-04-30'),('2014-12-31',762.807e9,'2015-04-30'),('2025-12-31',3809.05e9,'2026-04-16')]
ann['TSM']=pd.concat([ann['TSM'],pd.DataFrame([(pd.Timestamp(a),b,pd.Timestamp(c)) for a,b,c in extra],columns=['end','val','filed'])])
def g_at(t,d):
    A=ann[t]; A=A[A.filed<=d]
    if A.empty: return np.nan
    v=A.sort_values('filed').groupby('end').val.last(); E=v.index.max()
    if (d-E).days>470: return np.nan
    prev=v[(v.index<E)&((E-v.index).days<400)]
    return v[E]/prev.iloc[-1]-1 if len(prev) else np.nan
FU=pd.read_pickle('/tmp/claude-0/orbit_fund.pkl'); T=sorted(FU.t.unique())
rows=[]
for d in O.month_ends():
    d=pd.Timestamp(d); me=d+pd.offsets.MonthEnd(0)
    for t in FOREIGN: rows.append(dict(me=me,t=t,mcap=1e12,g_annual=g_at(t,d)))
FU2=pd.concat([FU,pd.DataFrame(rows)],ignore_index=True)
_orig=U.members_on
U.members_on=lambda d: _orig(d)+FOREIGN
out={}
selA=pd.read_pickle('/tmp/claude-0/orbit_sel_final.pkl'); s,e=O.run(selA); out['Orbit']=O.metrics(s,e)
sel,ranks=O.selections(FU2,T+FOREIGN,'g_annual'); s2,e2=O.run(sel); out['Orbit + TSM, ASML, ARM']=O.metrics(s2,e2)
for t in FOREIGN:
    held=sum(t in v for v in sel.values()); out['Orbit + TSM, ASML, ARM'][f'months holding {t}']=held
U.members_on=lambda d: _orig(d)+['TSM','ASML']
sel3,_=O.selections(FU2,T+['TSM','ASML'],'g_annual'); s3,e3=O.run(sel3); out['Orbit + TSM, ASML']=O.metrics(s3,e3)
U.members_on=lambda d: _orig(d)+['TSM']
sel4,_=O.selections(FU2,T+['TSM'],'g_annual'); s4,e4=O.run(sel4); out['Orbit + TSM only']=O.metrics(s4,e4)
R=pd.DataFrame(out).T.round(1); print(R.to_string()); R.to_csv('/mnt/project-files/orbit/additions/foreign_results.csv')
for nm,(a,b) in {'2012-19':('2012','2019'),'2020-26':('2020','2026')}.items():
    f=lambda x: 100*((1+x.loc[a:b]).prod()**(252/len(x.loc[a:b]))-1)
    print(nm,'Orbit %.1f  +3 foreign %.1f  +TSM %.1f'%(f(s),f(s2),f(s4)))
last=max(sel); print('today with foreign:', sel[last]); print(ranks[ranks.date==last.date()].sort_values('rev_growth',ascending=False).head(14).to_string(index=False))
print({t:round(g_at(t,pd.Timestamp('2026-12-04')),3) for t in FOREIGN})

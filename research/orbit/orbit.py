"""ORBIT (finalized Dec 7 2026). Long-only, halal-friendly (no margin, no shorts, cash at 0%).
1) Candidates each month-end: S&P 500 members that day (point-in-time) whose SEC industry code is semiconductors (3674),
   chip equipment (3559), electronic test (3825) or optical inspection (3827); market cap >= $1B; >= 1 year of prices.
2) Rank by revenue growth = trailing-12-month revenue at the latest reported quarter vs 12 months earlier
   (revenue.py; only filings already published by that month-end). Hold the top half (at least 2), equal weight; weights drift until next month-end.
3) Gravity gear scales the whole book daily: 1/3 each for S&P 500 > 200-day avg, dollar (DXY) < 200-day avg,
   10-year yield not up more than 0.30 points in 20 days. Signal at close, applied the next day. Rest in cash (0%).
4) Costs: 0.10% of every dollar traded (monthly rebalance turnover + gear changes)."""
import sys, json, pathlib, functools, numpy as np, pandas as pd
sys.path.insert(0,'/mnt/project-files/gravity/l2'); sys.path.insert(0,'/mnt/project-files/orbit')
import fundamentals as F, universe as U
L2=pathlib.Path('/tmp/claude-0/l2'); MAC=pathlib.Path('/tmp/claude-0/macro'); OUT=pathlib.Path('/mnt/project-files/orbit')
LAST=pd.Timestamp('2026-12-04'); COST=0.001; SICS={3674,3559,3825,3827}
@functools.lru_cache(None)
def px(t):
    f=L2/'prices'/f'{t}.csv'
    if not f.exists(): return None
    d=pd.read_csv(f,index_col=0,parse_dates=True).dropna(); d=d[d.close>0]; return d.loc[:LAST]
IDX=px('SOXX').loc['2011-01-01':].index
def sic(t):
    f=L2/'sec'/f'{t}_meta.json'
    return int(json.load(open(f)).get('sic') or 0) if f.exists() else 0
def candidates_universe():
    ts=sorted({U.data_ticker(t,d) for d,tt in U.membership() for t in tt})
    # 'TE' in the 2001-16 index was TECO Energy (a utility); the SEC map now points TE to T1 Energy, so drop it
    return [t for t in ts if sic(t) in SICS and t!='TE']
def fundamentals(tickers):
    rows=[]
    for t in tickers:
        try: d=F.build(t)
        except Exception as e: print('no fundamentals',t,e); continue
        d=d[['rev','mcap']].copy(); d['t']=t; rows.append(d)
    FU=pd.concat(rows).rename_axis('me').reset_index().sort_values(['t','me'])
    FU['rev_growth']=FU.rev/FU.groupby('t').rev.shift(12)-1
    return FU
def month_ends():
    s=pd.Series(IDX,index=IDX); return list(s.groupby(IDX.to_period('M')).last().values)
def selections(FU, tickers, col='rev_growth'):
    sel={}; ranks=[]
    for d in month_ends():
        d=pd.Timestamp(d); me=d+pd.offsets.MonthEnd(0)
        mem=set(U.members_on(d)); pool=[]
        for t in tickers:
            if t not in mem: continue
            p=px(t)
            if p is None or len(p.loc[:d])<261 or d not in p.index: continue
            r=FU[(FU.t==t)&(FU.me==me)]
            if r.empty or not (r.mcap.iloc[0]>=1e9): continue
            pool.append((t,r[col].iloc[0]))
        z=pd.DataFrame(pool,columns=['t','g'])
        ok=z.dropna()
        pick=list(z.t) if len(ok)<4 else list(ok.nlargest(max(2,len(ok)//2),'g').t)
        sel[d]=pick
        for t,g in pool: ranks.append(dict(date=d.date(),t=t,rev_growth=g,held=t in pick))
    return sel, pd.DataFrame(ranks)
@functools.lru_cache(None)
def gear():
    c=lambda n: pd.read_csv(MAC/f'{n}.csv',index_col=0,parse_dates=True).close.loc[:LAST]
    X=pd.concat([c('SPX').rename('SPX'),c('DXY').rename('DXY'),c('TNX10Y').rename('TY')],axis=1).sort_index(); X=X[X.SPX.notna()].ffill(limit=3)
    ty=(X.TY-X.TY.shift(20))*100
    return ((X.SPX>X.SPX.rolling(200).mean()).astype(float)+(X.DXY<X.DXY.rolling(200).mean())+(ty<30))/3
def book_returns(sel):
    """daily return of the stock book (100% invested), monthly rebalanced, weights drift; plus rebalance cost per day"""
    C=pd.DataFrame({t:px(t).close for t in set().union(*sel.values())}).reindex(IDX)
    R=C.pct_change(fill_method=None)
    months=sorted(sel); port=pd.Series(0.0,index=IDX); tc=pd.Series(0.0,index=IDX); w_prev=pd.Series(dtype=float)
    for i,m in enumerate(months):
        b=months[i+1] if i+1<len(months) else IDX[-1]+pd.Timedelta(days=1)
        days=IDX[(IDX>m)&(IDX<=b)]
        if len(days)==0 or not sel[m]: continue
        w0=pd.Series(1/len(sel[m]),index=sel[m]); k=w0.index.union(w_prev.index)
        tc.loc[days[0]]=COST*(w0.reindex(k).fillna(0)-w_prev.reindex(k).fillna(0)).abs().sum()
        g=(1+R.loc[days,sel[m]].fillna(0)).cumprod(); val=(g*w0).sum(axis=1)
        port.loc[days]=val.values/np.r_[1.0,val.values[:-1]]-1
        we=g.iloc[-1]*w0; w_prev=we/we.sum()
    return port, tc
def run(sel, use_gear=True, delay=1, cost_mult=1.0, G=None):
    r,tc=book_returns(sel)
    e=(G if G is not None else gear()) if use_gear else pd.Series(1.0,index=IDX)
    e=e.reindex(IDX).ffill().shift(delay).fillna(1).clip(0,1)
    s=e*r-cost_mult*(COST*e.diff().abs().fillna(0)+tc*e)
    return s.loc['2012-01-01':], e.loc['2012-01-01':]
def metrics(s, e=None):
    E=(1+s).cumprod(); y=(s.index[-1]-s.index[0]).days/365.25
    yr=E.groupby(E.index.year).last(); yr=yr/yr.shift(1).fillna(1)-1
    return dict(CAGR=100*(E.iloc[-1]**(1/y)-1), worst_drop=100*(E/E.cummax()-1).min(), final_x=E.iloc[-1],
                invested=100*e.mean() if e is not None else np.nan, losing_years=int((yr<0).sum()), worst_year=100*yr.min(), best_year=100*yr.max())
if __name__=='__main__':
    T=candidates_universe(); print('candidates ever:',len(T),T)
    FU=fundamentals(T)
    import revenue as RV
    dates=[pd.Timestamp(d) for d in month_ends()]
    G=pd.concat([RV.growth_series(t,dates) for t in T]); G['me']=G.date+pd.offsets.MonthEnd(0)
    FU=FU.merge(G[['me','t','g_annual','g_ttm']],on=['me','t'],how='left'); FU.to_pickle('/tmp/claude-0/orbit_fund.pkl')
    for col,lab in [('rev_growth','old annual (Dec 3 version)'),('g_annual','annual, fixed')]:
        sv,_=selections(FU,T,col); sv_s,sv_e=run(sv); print(lab, {k:round(v,2) for k,v in metrics(sv_s,sv_e).items()})
        pd.to_pickle(sv,f'/tmp/claude-0/orbit_sel_{col}.pkl')
    sel,ranks=selections(FU,T,'g_ttm'); pd.to_pickle(sel,'/tmp/claude-0/orbit_sel.pkl'); ranks.to_csv(OUT/'monthly_rankings.csv',index=False)
    s,e=run(sel); E=(1+s).cumprod(); E.rename('equity').to_csv(OUT/'orbit_equity.csv')
    sa,ea=run(sel,use_gear=False)
    yr=E.groupby(E.index.year).last(); yr=100*(yr/yr.shift(1).fillna(1)-1)
    print(pd.DataFrame({'Orbit':metrics(s,e),'Same stocks, no gear':metrics(sa,ea)}).round(2))
    print('by year:',yr.round(1).to_dict())
    last=max(sel); print('latest month-end', last.date(), 'holdings', sel[last])
    print(ranks[ranks.date==last.date()].sort_values('rev_growth',ascending=False).to_string(index=False))
    print('gear on', LAST.date(), gear().loc[:LAST].iloc[-1])

"""Point-in-time revenue growth from SEC XBRL, two definitions, both using only filings published by each month-end:
 annual: latest fiscal-year revenue vs the fiscal year before it (fixes the old 'same 10-K twice -> 0% growth' quirk)
 ttm:    trailing-12-month revenue at the latest reported quarter vs 12 months earlier.
         TTM = prior fiscal year + current year-to-date - prior year-to-date (10-Q YTD figures incl. comparatives)."""
import pandas as pd, numpy as np, pathlib
SEC=pathlib.Path('/tmp/claude-0/l2/sec')
TAGS=['Revenues','RevenueFromContractWithCustomerExcludingAssessedTax','SalesRevenueNet','RevenueFromContractWithCustomerIncludingAssessedTax','SalesRevenueGoodsNet']
def load(t):
    f=pd.read_csv(SEC/f'{t}_facts.csv')
    f=f[f.tag.isin(TAGS)&(f.unit=='USD')&f.start.notna()&f.form.astype(str).str.match(r'10-[KQ]')].copy()
    for c in ['start','end','filed']: f[c]=pd.to_datetime(f[c])
    f['dur']=(f.end-f.start).dt.days
    return f.sort_values('filed')
def _val(K, end, dmin, dmax, dur=None):
    r=K[((K.end-end).dt.days.abs()<=10)&(K.dur>=dmin)&(K.dur<=dmax)]
    if dur is not None: r=r[(r.dur-dur).abs()<=10]
    if r.empty: return np.nan, None
    r=r.groupby(['tag','start','end']).last().reset_index()   # latest filed per tag/period
    if dur is None and dmax<350: r=r[r.dur==r.dur.max()]     # longest year-to-date
    i=r.val.idxmax(); return r.val.max(), r.loc[i]
def ttm(K, E):
    a,_=_val(K,E,350,380)
    if np.isfinite(a): return a
    y,row=_val(K,E,80,300)
    if row is None: return np.nan
    ap,_=_val(K,row.start-pd.Timedelta(days=1),350,380)
    yp,_=_val(K,E-pd.Timedelta(days=364),80,300,dur=row.dur)
    return ap+y-yp
def growth_series(t, dates):
    f=load(t); out=[]
    for d in dates:
        K=f[f.filed<=d]
        if K.empty: out.append((d,np.nan,np.nan)); continue
        A=K[(K.dur>=350)&(K.dur<=380)]
        ga=np.nan
        if len(A):
            Ea=A.end.max()
            if (d-Ea).days<=470:
                a1,_=_val(K,Ea,350,380); a0,_=_val(K,Ea-pd.Timedelta(days=364),350,380); ga=a1/a0-1 if a0 and a0>0 else np.nan
        E=K[(K.dur>=80)].end.max(); gt=np.nan
        if (d-E).days<=200:
            t1=ttm(K,E); t0=ttm(K,E-pd.Timedelta(days=364)); gt=t1/t0-1 if t0 and t0>0 else np.nan
        out.append((d,ga,gt))
    return pd.DataFrame(out,columns=['date','g_annual','g_ttm']).assign(t=t)

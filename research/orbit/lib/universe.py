"""Point-in-time S&P 500 membership mapped to the Yahoo ticker that holds each company's price history.
members(date) -> list of data tickers that were in the index on that date and have a price that day.
Source: fja05680/sp500 historical components (cleaned by its author; pre-2019 rows already use later tickers for many renames)."""
import pandas as pd, pathlib, functools
RAW=pathlib.Path('/tmp/claude-0/l2/raw'); P=pathlib.Path('/tmp/claude-0/l2/prices')
# old index ticker -> ticker whose Yahoo history continues the same company (renames only; acquisitions are NOT mapped)
RENAME={'ANTM':'ELV','BLL':'BALL','HCP':'DOC','PEAK':'DOC','SYMC':'GEN','NLOK':'GEN','WLTW':'WTW','FLT':'CPAY',
        'BHGE':'BKR','TMK':'GL','HRS':'LHX','ARNC':'HWM','CTL':'LUMN','UTX':'RTX','ABC':'COR','PKI':'RVTY','JEC':'J',
        'MMC':'MRSH','BK':'BNY','FI':'FISV','DWDP':'DD','FB':'META','GPS':'GAP','LB':'BBWI'}
def data_ticker(t, date):
    if t=='IR' and date<pd.Timestamp('2020-03-03'): return 'TT'   # old Ingersoll-Rand became Trane; new IR is Gardner Denver
    return RENAME.get(t,t)
@functools.lru_cache(None)
def membership():
    h=pd.read_csv(RAW/'sp500_hist.csv',parse_dates=['date']).sort_values('date'); h=h[h.date>='2009-01-01']
    return [(r.date, r.tickers.split(',')) for r in h.itertuples()]
@functools.lru_cache(None)
def load(t):
    f=P/f'{t}.csv'
    if not f.exists(): return None
    d=pd.read_csv(f,index_col=0,parse_dates=True)
    return d if len(d) and 'close' in d else None
def members_on(date):
    """data tickers in the index as of the latest membership row <= date"""
    rows=membership(); last=None
    for d,ts in rows:
        if d<=date: last=ts
        else: break
    return sorted({data_ticker(t,date) for t in (last or [])})
def panel(field='close', start='2008-01-01'):
    ts=sorted({data_ticker(t,d) for d,tt in membership() for t in tt})
    S={t:load(t)[field] for t in ts if load(t) is not None}
    return pd.DataFrame(S).loc[start:]
def membership_mask(index):
    """DataFrame(dates x data tickers) True if the company was in the index that day"""
    rows=membership(); cols=sorted({data_ticker(t,d) for d,tt in rows for t in tt})
    out=pd.DataFrame(False,index=index,columns=cols)
    for i,(d,tt) in enumerate(rows):
        e=rows[i+1][0] if i+1<len(rows) else index[-1]+pd.Timedelta(days=1)
        sel=(index>=d)&(index<e)
        if sel.any():
            # IR mapping changes by date: handle by splitting on 2020-03-03
            for t in tt:
                if t=='IR':
                    out.loc[sel&(index<pd.Timestamp('2020-03-03')),'TT']=True; out.loc[sel&(index>=pd.Timestamp('2020-03-03')),'IR']=True
                else: out.loc[sel,RENAME.get(t,t)]=True
    return out
if __name__=='__main__':
    C=panel('close'); Mk=membership_mask(C.index).reindex(columns=C.columns,fill_value=False)
    full=membership_mask(C.index)
    usable=(Mk & C.notna()).sum(axis=1); total=full.sum(axis=1)
    for d in ['2010-01-04','2012-01-03','2015-01-02','2018-01-02','2020-01-02','2022-01-03','2024-01-02','2026-11-27']:
        i=C.index[C.index.get_indexer([pd.Timestamp(d)],method='nearest')[0]]
        print(i.date(), int(total[i]),'members, with prices', int(usable[i]), f'{100*usable[i]/total[i]:.0f}%')
    Mk.to_pickle('/tmp/claude-0/l2/mask.pkl'); C.to_pickle('/tmp/claude-0/l2/close.pkl')

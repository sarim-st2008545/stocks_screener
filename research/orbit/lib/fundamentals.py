"""Point-in-time monthly fundamentals + AAOIFI halal screen from SEC XBRL.
Every value is only used from its SEC filing date onward (no look-ahead).
Market cap = shares (cover page, summed across share classes) x split factor x split-adjusted close."""
import pandas as pd, numpy as np, json, pathlib
SEC=pathlib.Path('/tmp/claude-0/l2/sec'); RAWPX=pathlib.Path('/tmp/claude-0/l2/raw_px')
ME=pd.date_range('2009-06-30','2026-12-31',freq='ME')  # Dec 2026 = filings known as of today (Dec 7)
def asof_instant(f, tags, stale=270):
    """month-end series: latest balance-sheet value (max period end among filings filed <= date); max across tags of that end"""
    r=f[f.tag.isin(tags)&f.start.isna()&f.form.str.match(r'10-[KQ]',na=False)].copy()
    return _asof(r, stale)
def asof_annual(f, tags, stale=470):
    r=f[f.tag.isin(tags)&f.start.notna()&f.form.str.match(r'10-K',na=False)].copy()
    if r.empty: return pd.Series(np.nan,index=ME)
    dur=(pd.to_datetime(r.end)-pd.to_datetime(r.start)).dt.days; r=r[(dur>340)&(dur<390)]
    return _asof(r, stale)
def _asof(r, stale):
    out=pd.Series(np.nan,index=ME)
    if r.empty: return out
    r['end']=pd.to_datetime(r.end); r['filed']=pd.to_datetime(r.filed); r=r[r.unit.isin(['USD','shares','USD/shares'])]
    # value for an (end) as known at a filed date: max across tags among rows filed so far for that end (restatements: latest filed wins per tag)
    r=r.sort_values('filed')
    best_end=None; state={}; known={}  # known[end][tag]=val
    ev=[]
    for row in r.itertuples():
        known.setdefault(row.end,{})[row.tag]=row.val
        if best_end is None or row.end>=best_end: best_end=row.end
        ev.append((row.filed,best_end,max(known[best_end].values())))
    E=pd.DataFrame(ev,columns=['filed','end','val']).groupby('filed').last()
    idx=E.index.searchsorted(ME,side='right')-1
    for i,(d,k) in enumerate(zip(ME,idx)):
        if k>=0 and (d-E.end.iloc[k]).days<=stale: out.iloc[i]=E.val.iloc[k]
    return out
def shares(f):
    """share-count events (filed, end, val). Sources in priority order: cover-page shares (summed across classes),
    balance-sheet shares, diluted weighted-average shares (covers multi-class companies whose class counts are dimensional)."""
    ev=[]
    for pri,(tag,inst) in enumerate([('EntityCommonStockSharesOutstanding',None),('CommonStockSharesOutstanding',True),('WeightedAverageNumberOfDilutedSharesOutstanding',False)]):
        r=f[(f.tag==tag)&(f.unit=='shares')].copy()
        if inst is True: r=r[r.start.isna()]
        if inst is False: r=r[r.start.notna()]
        if r.empty: continue
        r['end']=pd.to_datetime(r.end); r['filed']=pd.to_datetime(r.filed)
        g=r.groupby(['filed','end']).val.sum().reset_index() if tag.startswith('Entity') else r.groupby(['filed','end']).val.last().reset_index()
        g['pri']=pri; ev.append(g)
    # last resort: implied diluted shares = net income / diluted EPS for the same period
    ni=f[(f.tag=='NetIncomeLoss')&f.start.notna()][['start','end','filed','val']]; ep=f[(f.tag=='EarningsPerShareDiluted')&f.start.notna()][['start','end','filed','val']]
    if len(ni) and len(ep):
        j=ni.merge(ep,on=['start','end','filed'],suffixes=('_ni','_eps')); j=j[j.val_eps.abs()>0.05]
        if len(j):
            g=pd.DataFrame(dict(filed=pd.to_datetime(j.filed),end=pd.to_datetime(j.end),val=(j.val_ni/j.val_eps).abs())).groupby(['filed','end']).val.median().reset_index(); g['pri']=9; ev.append(g)
    if not ev: return None
    E=pd.concat(ev).sort_values(['filed','end','pri'],ascending=[True,False,True]).groupby('filed').first().reset_index()
    return E.set_index('filed')[['end','val']]
def split_factor_after(t):
    f=RAWPX/f'{t}.csv'
    if not f.exists(): return None,None
    d=pd.read_csv(f,index_col=0,parse_dates=True); s=d.split.replace(0,1).fillna(1)
    after=s[::-1].cumprod()[::-1].shift(-1).fillna(1)   # product of splits strictly after each date
    return d.close_split_adj, after
EXCL_SIC=set(range(6000,6300))|set(range(6300,6412))|{6798,6770,6199,6726,6792,6795}|set(range(2082,2086))|set(range(2100,2200))|{5180,5181,5182,5921,2011,2013}|set(range(7990,8000))|{7011,7812,7819,7822,7829,7841,4833,4841}
EXCL_T={'TSN','HRL','SFD','LVS','WYNN','MGM','CZR','PENN','DKNG','LNW','BF.B','STZ','TAP','MO','PM','DEO'}
def build(t):
    m=json.load(open(SEC/f'{t}_meta.json')); dt={'start':str,'end':str,'filed':str,'form':str}; f=pd.read_csv(SEC/f'{t}_facts.csv',dtype=dt)
    if (SEC/f'{t}_predfacts.csv').exists(): f=pd.concat([pd.read_csv(SEC/f'{t}_predfacts.csv',dtype=dt),f],ignore_index=True)
    debt_a=asof_instant(f,['LongTermDebt','LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities','DebtAndCapitalLeaseObligations','DebtLongtermAndShorttermCombinedAmount'])
    ltnc=asof_instant(f,['LongTermDebtNoncurrent','LongTermDebtAndCapitalLeaseObligations']); cur=asof_instant(f,['DebtCurrent','LongTermDebtCurrent','LongTermDebtAndCapitalLeaseObligationsCurrent'])
    stb=asof_instant(f,['ShortTermBorrowings','CommercialPaper'])
    debt=pd.concat([debt_a.fillna(0)+stb.fillna(0), ltnc.fillna(0)+cur.fillna(0)+stb.fillna(0)],axis=1).max(axis=1)
    has_debt_tag=pd.concat([debt_a,ltnc,cur,stb],axis=1).notna().any(axis=1)
    # fallback when debt is reported only under company-specific tags: infer from interest expense (debt ~ interest / 5%)
    ie=asof_annual(f,['InterestExpense'])
    rev0=asof_annual(f,['Revenues','RevenueFromContractWithCustomerExcludingAssessedTax','SalesRevenueNet','RevenueFromContractWithCustomerIncludingAssessedTax','SalesRevenueGoodsNet'])
    infer=(debt<=0)&(ie>0.002*rev0.fillna(np.inf))
    debt=debt.where(~infer, ie/0.05); debt_inferred=infer
    cash=pd.concat([asof_instant(f,['CashAndCashEquivalentsAtCarryingValue','CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents','Cash']).fillna(0)
                    +asof_instant(f,['ShortTermInvestments','MarketableSecuritiesCurrent','AvailableForSaleSecuritiesDebtSecuritiesCurrent','AvailableForSaleSecuritiesCurrent']).fillna(0),
                    asof_instant(f,['CashAndShortTermInvestments'])],axis=1).max(axis=1)
    cash=cash+asof_instant(f,['MarketableSecuritiesNoncurrent','AvailableForSaleSecuritiesDebtSecuritiesNoncurrent']).fillna(0)
    rev=asof_annual(f,['Revenues','RevenueFromContractWithCustomerExcludingAssessedTax','SalesRevenueNet','RevenueFromContractWithCustomerIncludingAssessedTax','SalesRevenueGoodsNet'])
    intinc=asof_annual(f,['InvestmentIncomeInterest','InvestmentIncomeInterestAndDividend','InterestIncomeOther'])
    gp=asof_annual(f,['GrossProfit']); cogs=asof_annual(f,['CostOfRevenue','CostOfGoodsAndServicesSold']); gp=gp.fillna(rev-cogs)
    ni=asof_annual(f,['NetIncomeLoss']); cfo=asof_annual(f,['NetCashProvidedByUsedInOperatingActivities']); capex=asof_annual(f,['PaymentsToAcquirePropertyPlantAndEquipment'])
    assets=asof_instant(f,['Assets']); eq=asof_instant(f,['StockholdersEquity']); recv=asof_instant(f,['AccountsReceivableNetCurrent'])
    # market cap
    sh=shares(f); px,after=split_factor_after(t); mcap=pd.Series(np.nan,index=ME)
    if sh is not None and px is not None and len(px):
        pm=px.resample('ME').last().reindex(ME)
        S=after.reindex(pd.to_datetime(sh.end),method='bfill').fillna(1).values
        adj=pd.Series(sh.val.values*S,index=sh.index)            # share count in today's split basis
        vals=adj.values; keep=[]; acc=[]; streak=0
        for v in vals:                                           # drop filer typos (e.g. x1,000,000): >2.5x away from median of last accepted values
            ok=(not acc) or (1/2.5 < v/np.median(acc[-4:]) < 2.5)
            if not ok:
                streak+=1
                if streak>=3: acc=[]; ok=True                     # three in a row: the old baseline was the outlier, restart
            if ok: streak=0; acc.append(v)
            keep.append(ok)
        adj=adj[keep]; ends=sh.end[keep]
        k=adj.index.searchsorted(ME,side='right')-1
        sh_m=pd.Series([adj.iloc[j] if j>=0 and (d-ends.iloc[j]).days<=200 else np.nan for d,j in zip(ME,k)],index=ME)
        mcap=sh_m*pm
        if 'rev' in dir(): pass
    sic=int(m['sic']) if m.get('sic') else -1
    D=pd.DataFrame(dict(debt=debt.where(has_debt_tag|assets.notna()|infer),debt_inferred=debt_inferred,cash=cash,rev=rev,intinc=intinc,gp=gp,ni=ni,cfo=cfo,capex=capex,assets=assets,equity=eq,recv=recv,mcap=mcap))
    D['t']=t; D['sic']=sic; D['name']=m['name']
    return D
def screen(D):
    mc=D.groupby('t').mcap.transform(lambda s:s.rolling(12,min_periods=3).mean())
    D['debt_r']=D.debt.fillna(0)/mc; D['cash_r']=D.cash.fillna(0)/mc; D['int_r']=(D.intinc.fillna(0)/D.rev).fillna(0)
    D['biz_ok']=~(D.sic.isin(EXCL_SIC)|D.t.isin(EXCL_T))
    D['halal']=D.biz_ok&(D.debt_r<0.30)&(D.cash_r<0.30)&(D.int_r<0.05)&mc.notna()
    return D
if __name__=='__main__':
    import sys
    ts=sorted(p.name[:-10] for p in SEC.glob('*_meta.json') if not p.name.startswith('_'))
    parts=[]
    for i,t in enumerate(ts):
        try: parts.append(build(t))
        except Exception as e: print('fail',t,e)
    D=pd.concat(parts); D.index.name='date'; D=D.reset_index()
    D=screen(D)
    D.to_pickle('/tmp/claude-0/l2/fund.pkl')
    print('companies',D.t.nunique())

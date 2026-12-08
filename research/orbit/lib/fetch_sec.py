"""Pull from SEC EDGAR, for every company with prices in the point-in-time S&P 500 set:
 - submissions: SIC industry code, name, list of 8-K filings with item 2.02 (earnings releases)
 - companyfacts (XBRL): balance-sheet / income tags needed for the AAOIFI screen, quality and earnings-surprise signals
Saved compactly to /tmp/claude-0/l2/sec/<TICKER>_facts.csv, <TICKER>_meta.json. Rate limited to <10 req/s per SEC policy."""
import json, time, pathlib, requests, pandas as pd, sys, threading
from concurrent.futures import ThreadPoolExecutor
OUT=pathlib.Path('/tmp/claude-0/l2/sec'); OUT.mkdir(parents=True,exist_ok=True)
H={'User-Agent':'AuraQuant-research research@example.com','Accept-Encoding':'gzip, deflate'}
TAGS={'us-gaap':['LongTermDebt','LongTermDebtNoncurrent','LongTermDebtCurrent','DebtCurrent','ShortTermBorrowings','CommercialPaper',
   'LongTermDebtAndCapitalLeaseObligations','LongTermDebtAndCapitalLeaseObligationsCurrent','DebtLongtermAndShorttermCombinedAmount',
   'LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities','DebtAndCapitalLeaseObligations','LongTermDebtFairValue',
   'CashAndCashEquivalentsAtCarryingValue','CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents','Cash','CashAndShortTermInvestments',
   'ShortTermInvestments','MarketableSecuritiesCurrent','AvailableForSaleSecuritiesDebtSecuritiesCurrent','AvailableForSaleSecuritiesCurrent',
   'MarketableSecuritiesNoncurrent','AvailableForSaleSecuritiesDebtSecuritiesNoncurrent','LongTermInvestments','AccountsReceivableNetCurrent',
   'Revenues','RevenueFromContractWithCustomerExcludingAssessedTax','SalesRevenueNet','RevenueFromContractWithCustomerIncludingAssessedTax','SalesRevenueGoodsNet',
   'InvestmentIncomeInterest','InvestmentIncomeInterestAndDividend','InterestAndOtherIncome','InterestIncomeOther','InvestmentIncomeNonoperating',
   'GrossProfit','CostOfRevenue','CostOfGoodsAndServicesSold','OperatingIncomeLoss','NetIncomeLoss','Assets','StockholdersEquity','LiabilitiesCurrent','AssetsCurrent',
   'NetCashProvidedByUsedInOperatingActivities','PaymentsToAcquirePropertyPlantAndEquipment','EarningsPerShareDiluted','EarningsPerShareBasic',
   'CommonStockSharesOutstanding','WeightedAverageNumberOfDilutedSharesOutstanding','ResearchAndDevelopmentExpense','InterestExpense'],
 'dei':['EntityCommonStockSharesOutstanding','EntityPublicFloat']}
lock=threading.Lock(); last=[0.0]
def get(url):
    for k in range(5):
        with lock:
            w=0.13-(time.time()-last[0])
            if w>0: time.sleep(w)
            last[0]=time.time()
        try:
            r=requests.get(url,headers=H,timeout=60)
            if r.status_code==200: return r.json()
            if r.status_code==404: return None
        except Exception: pass
        time.sleep(2*(k+1))
    return None
def one(t,cik):
    fm=OUT/f'{t}_meta.json'; ff=OUT/f'{t}_facts.csv'
    if fm.exists() and ff.exists(): return 'cached'
    s=get(f'https://data.sec.gov/submissions/CIK{cik:010d}.json')
    if s is None: return 'no submissions'
    fil=[s['filings']['recent']]
    for f in s['filings'].get('files',[]):
        x=get(f"https://data.sec.gov/submissions/{f['name']}")
        if x: fil.append(x)
    e8=[]; forms=[]
    for f in fil:
        for form,fd,items,rd in zip(f['form'],f['filingDate'],f.get('items',['']*len(f['form'])),f.get('reportDate',['']*len(f['form']))):
            if form in ('8-K','8-K/A') and '2.02' in (items or ''): e8.append(fd)
            if form in ('10-K','10-Q','10-K/A','10-Q/A','20-F','40-F'): forms.append((form,fd,rd))
    meta=dict(t=t,cik=cik,name=s.get('name'),sic=s.get('sic'),sicd=s.get('sicDescription'),earn8k=sorted(set(e8)),periodic=forms,former=s.get('formerNames'))
    c=get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json')
    rows=[]
    if c:
        for tax,tags in TAGS.items():
            for tag in tags:
                u=c.get('facts',{}).get(tax,{}).get(tag)
                if not u: continue
                for unit,vals in u['units'].items():
                    for v in vals:
                        rows.append((tag,unit,v.get('start'),v['end'],v['val'],v['filed'],v.get('form'),v.get('fp'),v.get('fy'),v.get('frame')))
    pd.DataFrame(rows,columns=['tag','unit','start','end','val','filed','form','fp','fy','frame']).to_csv(ff,index=False)
    json.dump(meta,open(fm,'w'))
    return f'ok {len(rows)}'
if __name__=='__main__':
    sys.path.insert(0,'/mnt/project-files/gravity/l2'); import universe as U
    tick=pd.read_pickle('/tmp/claude-0/l2/close.pkl').columns.tolist()
    ct=get('https://www.sec.gov/files/company_tickers.json'); m={v['ticker'].upper():v['cik_str'] for v in ct.values()}
    json.dump(m,open(OUT/'_cikmap.json','w'))
    todo=[(t,m.get(t.replace('.','-'),m.get(t))) for t in tick]
    miss=[t for t,c in todo if c is None]; print('no CIK:',len(miss),miss,flush=True)
    todo=[(t,c) for t,c in todo if c]
    done=0
    with ThreadPoolExecutor(6) as ex:
        for t,res in zip([t for t,_ in todo], ex.map(lambda tc: one(*tc), todo)):
            done+=1
            if done%50==0 or not res.startswith(('ok','cached')): print(done,t,res,flush=True)
    print('finished',done)

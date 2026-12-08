"""Refresh everything Orbit needs: SEC filings for the chip candidates, prices (dividend-adjusted + split-only raw), macro for the gear.
S&P 500 membership: fja05680 file runs to Aug 18 2026; S&P releases of Sep 4 and Dec 4 2026 add/remove no chip companies, so it is carried forward."""
import sys, json, pathlib, pandas as pd, yfinance as yf
sys.path.insert(0,'/mnt/project-files/gravity/l2'); import fetch_sec as FS
L2=pathlib.Path('/tmp/claude-0/l2'); SEC=L2/'sec'
chips=json.load(open('/tmp/claude-0/semis_list.json'))
cik=json.load(open(SEC/'_cikmap.json'))
for t in chips:
    for s in ('_meta.json','_facts.csv'):
        p=SEC/f'{t}{s}'
        if p.exists(): p.rename(SEC/f'{t}{s}.old')
    print(t, FS.one(t, cik.get(t.replace('.','-'), cik.get(t))), flush=True)
END='2026-12-08'
tick=sorted(set(chips)|{'SOXX','SMH','QQQ','SPY','SPUS'})
df=yf.download(tick,start='2008-01-01',end=END,auto_adjust=True,group_by='ticker',progress=False,threads=True)
for t in tick:
    d=df[t].dropna(how='all'); d.columns=[c.lower() for c in d.columns]; d.to_csv(L2/'prices'/f'{t}.csv')
raw=yf.download(chips,start='2008-01-01',end=END,auto_adjust=False,actions=True,group_by='ticker',progress=False,threads=True)
for t in chips:
    d=raw[t][['Close','Stock Splits']].dropna(subset=['Close']); d.columns=['close_split_adj','split']; d.to_csv(L2/'raw_px'/f'{t}.csv')
M=pathlib.Path('/tmp/claude-0/macro')
for n,y in [('SPX','^GSPC'),('DXY','DX-Y.NYB'),('TNX10Y','^TNX'),('QQQ','QQQ'),('SPY','SPY'),('NDX','^NDX'),('VIX','^VIX')]:
    d=yf.download(y,start='1985-01-01',end=END,auto_adjust=True,progress=False)
    d.columns=[c[0].lower() if isinstance(c,tuple) else c.lower() for c in d.columns]
    d[['close','high','low','open','volume']].to_csv(M/f'{n}.csv'); print(n, d.index[-1].date())
print('SOXX last', pd.read_csv(L2/'prices'/'SOXX.csv').tail(1).values)

"""Download daily adjusted OHLCV (dividends + splits) from Yahoo for every ticker that was in the S&P 500 at any time since 2009.
Membership file: fja05680/sp500 'S&P 500 Historical Components & Changes (Updated).csv' saved to /tmp/claude-0/l2/raw/sp500_hist.csv.
Output: /tmp/claude-0/l2/prices/<TICKER>.csv (ephemeral)."""
import pandas as pd, yfinance as yf, pathlib, time, sys
RAW=pathlib.Path('/tmp/claude-0/l2/raw'); OUT=pathlib.Path('/tmp/claude-0/l2/prices'); OUT.mkdir(parents=True, exist_ok=True)
h=pd.read_csv(RAW/'sp500_hist.csv',parse_dates=['date']); h=h[h.date>='2009-01-01']
tick=sorted(set().union(*h.tickers.str.split(',').apply(set)))
todo=[t for t in tick if not (OUT/f'{t}.csv').exists()]
print(len(tick),'tickers,',len(todo),'to fetch', flush=True)
for i in range(0,len(todo),80):
    b=todo[i:i+80]; ymap={t:t.replace('.','-') for t in b}
    try:
        df=yf.download(list(ymap.values()), start='2008-01-01', end='2026-11-28', auto_adjust=True, group_by='ticker', progress=False, threads=True)
    except Exception as e:
        print('batch fail',e); time.sleep(5); continue
    for t,y in ymap.items():
        try: d=df[y].dropna(how='all')
        except KeyError: d=pd.DataFrame()
        d.columns=[c.lower() for c in d.columns]
        d.to_csv(OUT/f'{t}.csv')
    print(i+len(b),'done', flush=True)

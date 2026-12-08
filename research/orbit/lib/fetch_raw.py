"""Split history + split-adjusted (not dividend-adjusted) close, to rebuild the actual traded price for market-cap calculations."""
import pandas as pd, yfinance as yf, pathlib
OUT=pathlib.Path('/tmp/claude-0/l2/raw_px'); OUT.mkdir(parents=True,exist_ok=True)
tick=pd.read_pickle('/tmp/claude-0/l2/close.pkl').columns.tolist()
for i in range(0,len(tick),80):
    b=tick[i:i+80]; ym={t:t.replace('.','-') for t in b}
    df=yf.download(list(ym.values()),start='2008-01-01',end='2026-11-28',auto_adjust=False,actions=True,group_by='ticker',progress=False,threads=True)
    for t,y in ym.items():
        try: d=df[y][['Close','Stock Splits']].dropna(subset=['Close'])
        except KeyError: continue
        d.columns=['close_split_adj','split']; d.to_csv(OUT/f'{t}.csv')
    print(i+len(b),flush=True)

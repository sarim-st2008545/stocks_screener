"""Monte Carlo stress tests for Orbit (2012 - Dec 4 2026).
A) Bootstrap: rebuild 10,000 alternative 15-year histories by drawing random 1-month blocks of Orbit's real daily returns
   (keeps crash days, rallies and their clustering inside each month, shuffles the order of months).
B) Real-world sloppiness: 500 reruns with random gear delay (1-5 days), costs 1x-5x, and each chosen stock skipped with 20% chance.
C) Luck test: 500 reruns holding a RANDOM half of the same chip candidates each month (same gear) - does ranking by revenue growth matter?"""
import sys, pickle, numpy as np, pandas as pd
sys.path.insert(0,'/mnt/project-files/orbit'); import orbit as O
rng=np.random.default_rng(42)
sel=pd.read_pickle('/tmp/claude-0/orbit_sel_final.pkl'); pool=pd.read_pickle('/tmp/claude-0/orbit_pool.pkl')
s,e=O.run(sel); base=O.metrics(s,e); print('Orbit actual', {k:round(v,2) for k,v in base.items()})
# ---- A) block bootstrap by calendar month
months=[g.values for _,g in s.groupby(s.index.to_period('M'))]; nm=len(months)
def path_stats(r):
    E=np.cumprod(1+r); y=len(r)/252
    return E[-1]**(1/y)-1, (E/np.maximum.accumulate(E)-1).min(), E
N=10000; cag=np.empty(N); dd=np.empty(N); y1=[]; y3=[]; y5=[]; neg_years=np.empty(N)
for k in range(N):
    pick=rng.integers(0,nm,nm); r=np.concatenate([months[i] for i in pick])
    c,d,E=path_stats(r); cag[k]=c; dd[k]=d
    ye=E[np.minimum(np.arange(1,16)*252,len(E))-1]; yr=ye/np.r_[1,ye[:-1]]-1; neg_years[k]=(yr<0).sum()
    y1.append(E[251]); y3.append(E[3*252-1]); y5.append(E[5*252-1])
P=lambda x,q: np.percentile(x,q)
A=pd.DataFrame({'CAGR %':100*cag,'worst drop %':100*dd,'losing years (of 15)':neg_years})
print('\nA) bootstrap percentiles'); print(A.describe(percentiles=[.05,.25,.5,.75,.95]).round(1).T[['5%','25%','50%','75%','95%']])
probs={'CAGR below 0%':(cag<0).mean(),'CAGR below 10%':(cag<.10).mean(),'CAGR 20%+':(cag>=.20).mean(),'CAGR 25%+':(cag>=.25).mean(),
       'worst drop worse than -40%':(dd<-.40).mean(),'worst drop worse than -50%':(dd<-.50).mean()}
print({k:round(100*v,1) for k,v in probs.items()})
H=pd.DataFrame({'after 1 year':1000*np.array(y1),'after 3 years':1000*np.array(y3),'after 5 years':1000*np.array(y5)})
Hq=H.quantile([.05,.25,.5,.75,.95]).round(0); print('$1,000 grows to:'); print(Hq)
print('chance of being below $1,000:', {c:round(100*(H[c]<1000).mean(),1) for c in H})
A.to_csv('/mnt/project-files/orbit/mc_bootstrap.csv',index=False)
# ---- B) sloppiness
rowsB=[]
for k in range(500):
    delay=int(rng.integers(1,6)); cm=float(rng.uniform(1,5))
    sv={d:([t for t in v if rng.random()>0.2] or v[:1]) for d,v in sel.items()}
    sb,eb=O.run(sv,delay=delay,cost_mult=cm); m=O.metrics(sb,eb); rowsB.append(dict(delay=delay,cost_mult=cm,**m))
B=pd.DataFrame(rowsB); B.to_csv('/mnt/project-files/orbit/mc_sloppy.csv',index=False)
print('\nB) sloppy execution'); print(B[['CAGR','worst_drop']].describe(percentiles=[.05,.5,.95]).round(1).T[['min','5%','50%','95%','max']])
# ---- C) random half
rowsC=[]
for k in range(500):
    sv={}
    for d,v in sel.items():
        p=pool.get(d,v); sv[d]=list(rng.choice(p,size=min(len(v),len(p)),replace=False)) if p else v
    sc,ec=O.run(sv); rowsC.append(O.metrics(sc,ec))
C=pd.DataFrame(rowsC); C.to_csv('/mnt/project-files/orbit/mc_random_half.csv',index=False)
print('\nC) random half of chips + gear'); print(C[['CAGR','worst_drop']].describe(percentiles=[.05,.5,.95]).round(1).T[['min','5%','50%','95%','max']])
print('Orbit beats', round(100*(C.CAGR<base['CAGR']).mean(),1),'% of random-half runs')

import sys; sys.path[:0]=['scripts/global','.']
import numpy as np, pandas as pd
import v3_s1226_blcap as B
from tempest_arknet import gram_output as go
c,got=B.cases(2010,2021,15,20,10000)
c['tab']=[float(go.bl_clim_depth(r.lat,r.lon,str(r.t),None,B.TABLE)[0]) for r in c.itertuples()]
c['yr']=c.t.dt.year; c.to_pickle(sys.argv[1]); print(got,len(c))
med=lambda x: float(np.median(np.abs(x)))
c['grp']=c.zone+np.where(c.summer,' summer',' rest')
def loo(g):   # median of the station's other balloons, same season half
    v=g.to_numpy(); return pd.Series([np.median(np.delete(v,i)) if len(v)>1 else np.nan for i in range(len(v))],g.index)
c['sta']=c.groupby(['station','summer']).balloon.transform(loo)
fit=c.yr<=2018
for g,k in list({'desert summer':(c.zone=='desert')&c.summer}.items())+[(z+' all',c.zone==z) for z in('desert','tropics','middle','polar')]:
    q=c[k]; best=min(((med(q.balloon-a*q.tab),a) for a in np.arange(.5,1.5,.01)))
    f=q[q.yr<=2018]; af=min(((med(f.balloon-a*f.tab),a) for a in np.arange(.5,1.5,.01)))[1]; t=q[q.yr>=2019]
    print(f"{g:14s} n {len(q)} table {med(q.balloon-q.tab):.0f} | bias med {np.median(q.tab-q.balloon):+.0f} | best factor in sample {best[1]:.2f} -> {best[0]:.0f} | station's own other balloons {med((q.balloon-q.sta).dropna()):.0f} | factor fit<=2018 {af:.2f}: 2019-21 n {len(t)} {med(t.balloon-t.tab):.0f} -> {med(t.balloon-af*t.tab):.0f}")

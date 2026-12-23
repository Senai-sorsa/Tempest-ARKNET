"""Count stations below 35 deg with 2022-23 balloons to 18 km that no bench file holds and no locked place covers."""
import numpy as np, glob, os, csv
from tempest.geo import holdout as H
used={r['station'] for r in csv.DictReader(open('data/kit/rebuild/dev_cases.csv'))}|{r['station'] for r in csv.DictReader(open('data/kit/rebuild/b5_cases.csv'))}
n=[]
for f in sorted(glob.glob('data/igra_heights/*.npz')):
    s=os.path.basename(f)[:-4]
    if s in used: continue
    d=dict(np.load(f))
    if not len(d['time']): continue
    la=float(np.ravel(d['lat'])[0]); lo=float(np.ravel(d['lon'])[0])
    if abs(la)>=35: continue
    if H.locked_mask(np.array([la]), np.array([lo])).any(): continue
    y=d['time'].astype('M8[Y]').astype(int)+1970; k=(y==2022)|(y==2023)
    if not k.any(): continue
    u=d['u'][k]; h=d['heights']; ok=(u[:,(h>=0)&(h<=18000)]>-9000).mean(1)>.95
    if ok.sum()>=100: n.append((abs(la)<23,s,la,lo,int(ok.sum())))
print('new stations: <23 deg',sum(q[0] for q in n),' 23-35 deg',sum(not q[0] for q in n)); print([q[1:] for q in n if q[0]])

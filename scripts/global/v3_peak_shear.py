"""Peak shear 3-12 km on b5 (raw, 2019-21): mean peak, link of layers 4 apart, paired CRPS against reference nets (rules 0xc9, 0xd2).
Run from the repo root: python scripts/global/v3_peak_shear.py ARM REF [REF ...]   (names of data/kit/rebuild/b5_<name>.npz)"""
import sys,os; sys.path[:0]=[os.getcwd(),'scripts/global']
import numpy as np,pandas as pd
import v3_goal2_table as G
RB,H=G.RB,G.H
fc,ft=RB.case_files('b5'); c=pd.read_csv(fc); assert c.year.max()<=2021
with np.load(ft) as z: y={k:z[k].astype(float) for k in 'uvT'}
y['u'],y['v'],_=G.wind_qc.clean(y['u'],y['v'],H); ok=np.flatnonzero(np.isfinite(y['u']+y['v']+y['T']).all(1)); y={k:q[ok] for k,q in y.items()}
ref=G.load('clim_le2018',c,ok); keep=np.isfinite(ref['T'][...,0]).sum(1)>=30
st=c.station.to_numpy()[ok]; L=(H[:-1]>=3000)&(H[1:]<=12000)
sh=lambda q:(np.hypot(np.diff(q['u']),np.diff(q['v']))/np.diff(H))[...,L]*1e3
def link(s):
    s=s.reshape(-1,s.shape[-1]); s=s[np.isfinite(s).all(1)]; C=np.corrcoef(s.T); return np.mean(np.diag(C,4))
Y=sh(y); R={}; print('balloon peak',Y[keep].max(-1).mean().round(2),'link',link(Y).round(3),len(ok),keep.sum())
arm, refs = sys.argv[1], sys.argv[2:]
for n in (arm, *refs):
    s=sh(G.load(n,c,ok)); p=s.max(-1); R[n]={'k':G.score('3 shear 3-12',p[keep],Y[keep].max(-1))}
    print(n,'peak',np.nanmean(p[keep]).round(2),'link',link(s).round(3),'col-mean sd',np.nanstd(s.mean(-1)).round(2))
for b in refs:
    print(arm,'/',b,G.ratio(['k'],R[arm],R[b],st[keep]))

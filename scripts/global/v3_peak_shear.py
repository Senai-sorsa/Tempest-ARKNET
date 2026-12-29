"""Peak shear 3-12 km on b5 (raw, 2019-21; --cases b5e = 0x101, 1995-2000): mean peak, link of layers 4 apart, paired CRPS against reference nets (rules 0xc9, 0xd2).
Run from the repo root: python scripts/global/v3_peak_shear.py ARM REF [REF ...] [--cases b5e] [--out OUT.json]   (names of data/kit/rebuild/b5_<name>.npz)
b5e: old flights hold filled winds (straight lines between a few reported levels), which have no peak; flights with one at 3-12 km are left out."""
import argparse,json,sys,os; sys.path[:0]=[os.getcwd(),'scripts/global']
import numpy as np,pandas as pd
import v3_goal2_table as G
RB,H=G.RB,G.H
p=argparse.ArgumentParser(); p.add_argument('arm'); p.add_argument('refs',nargs='+'); p.add_argument('--cases',choices=('b5','b5e'),default='b5'); p.add_argument('--out'); a=p.parse_args()
arm,refs=a.arm.removeprefix(a.cases+'_'),[n.removeprefix(a.cases+'_') for n in a.refs]
if a.out and os.path.exists(a.out): raise SystemExit(f'{a.out} exists: never overwritten')
fc,ft=RB.case_files(a.cases); c=pd.read_csv(fc); assert c.year.between(*{'b5':(2019,2021),'b5e':(1995,2000)}[a.cases]).all()
with np.load(ft) as z: y={k:z[k].astype(float) for k in 'uvT'}
y['u'],y['v'],_=G.wind_qc.clean(y['u'],y['v'],H); ok=np.flatnonzero(np.isfinite(y['u']+y['v']+y['T']).all(1)); y={k:q[ok] for k,q in y.items()}
if a.cases=='b5': ref=G.load('clim_le2018',c,ok); keep=np.isfinite(ref['T'][...,0]).sum(1)>=30
else:
    from v3_every_row_pair import filled
    keep=~filled(np.stack([y['u'],y['v']],1),3000,12000)      # no climatology bench of these years
st=c.station.to_numpy()[ok]; L=(H[:-1]>=3000)&(H[1:]<=12000)
sh=lambda q:(np.hypot(np.diff(q['u']),np.diff(q['v']))/np.diff(H))[...,L]*1e3
def link(s):
    s=s.reshape(-1,s.shape[-1]); s=s[np.isfinite(s).all(1)]; C=np.corrcoef(s.T); return np.mean(np.diag(C,4))
Y=sh(y); R={}; print('balloon peak',Y[keep].max(-1).mean().round(2),'link',link(Y).round(3),len(ok),keep.sum())
for n in (arm, *refs):
    s=sh(G.load(n,c,ok,a.cases)); p=s.max(-1); R[n]={'k':G.score('3 shear 3-12',p[keep],Y[keep].max(-1))}
    print(n,'peak',np.nanmean(p[keep]).round(2),'link',link(s).round(3),'col-mean sd',np.nanstd(s.mean(-1)).round(2))
ra={}
for b in refs:
    q=ra[b]=G.ratio(['k'],R[arm],R[b],st[keep]); print(arm,'/',b,q)
if a.out:
    with open(a.out,'x',encoding='utf-8') as f: json.dump(dict(cases=a.cases,arm=f'{a.cases}_{arm}',flights=int(keep.sum()),complete=len(ok),stations=len(np.unique(st[keep])),balloon_peak=float(Y[keep].max(-1).mean()),ratio={f'{a.cases}_{b}':r for b,r in ra.items()}),f,indent=1)

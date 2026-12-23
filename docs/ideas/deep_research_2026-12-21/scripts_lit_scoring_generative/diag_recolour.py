"""Ceiling of a joint-structure fix: linear recolouring of member deviations (marginal sd kept) fitted on B5 2019-21, applied to DEV 2022-23.
z' = A z, A = L_t L_m^-1, C_t = lam*corr(truth resid) + (1-lam)*C_m on (u,v,T) >= 1 km. No mean shift, so only dependence changes."""
import os, sys, numpy as np, pandas as pd
exec(open(os.path.join(os.path.dirname(__file__), "diag_year_gap.py")).read().split("res = {}")[0])
from tempest.profiles.to_heights import HEIGHTS
Z = np.asarray(HEIGHTS)/1000; col = np.where((Z>=1))[0]; z1 = Z[col]; L = len(col)
def load(cs,tr,f):
    c = pd.read_csv(R+cs); k = (c.year<=2023).values
    y = np.concatenate([stream(R+tr,v,k)[:,col] for v in "uvT"],1).astype("f8"); x = np.concatenate([stream(f,v,k)[...,col] for v in "uvT"],-1).astype("f8")
    ok = np.isfinite(y).all(1); return y[ok], x[ok], c.station.values[k][ok]
def corr(a): a = a-a.mean(0); c = a.T@a/len(a); s = np.sqrt(np.diag(c)); return c/np.outer(s,s)
def A(y,x,lam):
    m,s = x.mean(1),x.std(1,ddof=1); Cm = corr(((x-m[:,None])/s[:,None]).reshape(-1,3*L)); Ct = lam*corr((y-m)/s)+(1-lam)*Cm; e = 1e-4*np.eye(3*L)
    def rt(C,p): w,V = np.linalg.eigh(C+e); return (V*w.clip(1e-6)**p)@V.T
    h = rt(Cm,.5); hi = rt(Cm,-.5); return hi@rt(h@Ct@h,.5)@hi      # optimal-transport map: the smallest change with the wanted covariance
def ap(x,a): m,s = x.mean(1,keepdims=True),x.std(1,ddof=1,keepdims=True); d = ((x-m)/s)@a.T; return m+s*d*np.sqrt(1/((a@Cx(x)@a.T).diagonal()))
def Cx(x): m,s = x.mean(1,keepdims=True),x.std(1,ddof=1,keepdims=True); return corr(((x-m)/s).reshape(-1,3*L))
def crps(x,y):
    m = x.shape[1]; xs = np.sort(x,1); w = (2*np.arange(1,m+1)-m-1)[None,:,None] if x.ndim==3 else (2*np.arange(1,m+1)-m-1)[None]
    return np.abs(x-(y[:,None])).mean(1)-(w*xs).sum(1)/(m*(m-1))
def scores(x,y):
    o = {}
    for i,v in enumerate("uvT"):
        X,Y = x[...,i*L:(i+1)*L],y[:,i*L:(i+1)*L]; c = crps(X,Y)
        for n,(a,b) in {"1-5":(1,5),"5-12":(5,12),"12-18":(12,18.1)}.items(): o[f"crps {v} {n}"] = c[:,(z1>=a)&(z1<b)].mean(1)
        g = 0
        for l in (1,2,4,8,16,24): g = g+((np.sqrt(np.abs(X[...,l:]-X[...,:-l])).mean(1)-np.sqrt(np.abs(Y[:,l:]-Y[:,:-l])))**2).mean(1)
        o[f"vario {v}"] = g; o[f"crps colmean {v}"] = crps(X.mean(-1),Y.mean(-1))
        j = (z1>=5)&(z1<12); o[f"crps {v} (12-17)-(5-10)"] = crps(X[...,(z1>=12)&(z1<17)].mean(-1)-X[...,(z1>=5)&(z1<10)].mean(-1), Y[:,(z1>=12)&(z1<17)].mean(-1)-Y[:,(z1>=5)&(z1<10)].mean(-1))
    return o
for s in (100,300):
    yb,xb,sb = load("b5_cases.csv","b5_truth.npz",R+f"b5_gxs_lr4nf4k_s{s}.npz"); yd,xd,sd_ = load("dev_cases.csv","dev_truth.npz",R+f"gxs_lr4nf4k_s{s}.npz")
    b = scores(xd,yd); st = np.unique(sd_); G = [np.where(sd_==q)[0] for q in st]
    for lam in (.5,.9):
        n = scores(ap(xd,A(yb,xb,lam)),yd); print(f"seed {s} lam {lam} n_fit {len(yb)} n_dev {len(yd)}"); rng = np.random.default_rng(0)
        for k in b:
            B = [n[k][i].mean()/b[k][i].mean()-1 for i in (np.concatenate([G[q] for q in rng.integers(0,len(G),len(G))]) for _ in range(300))]
            print(f"  {k:22} {100*(n[k].mean()/b[k].mean()-1):+.2f} % [{100*np.quantile(B,.025):+.2f},{100*np.quantile(B,.975):+.2f}]")

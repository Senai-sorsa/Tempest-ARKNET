"""Splice proposals on real rows. Gains fitted on years <= 2010, everything printed on 2011-2021 rows. 'now' is train.anchor_splice itself.
up = mu + lam*(a_up - mu_up - B(a_low - mu_low)) + (B + E)(d_low - mu_low).  B: gain of the base model's own draws. E: extra gain fitted on data rows."""
import numpy as np, sys
from tempest.generator.train import HEIGHTS
z=np.load(sys.argv[1]); H=np.asarray(HEIGHTS,float); s=int(np.searchsorted(H,11000.)); V="uvT"; rng=np.random.default_rng(0)
mu,dr,t,td,now,yr=z["mu"],z["dr"],z["t"],z["td"],z["now"],z["year"]; la=abs(z["lat"]); zi=np.digitize(la,[30,50]); fit,te=yr<=2010,yr>=2011
R,Rd,N=t-mu,td-mu,now-mu; A=dr-mu[:,None]; a=A[:,0].copy(); C=z["C"]; w=z["w"][s:]; nu=44-s; n=len(mu)
low=np.unique(np.r_[np.flatnonzero((H>=1000)&(H<11000))[::2],s-1]); LI=np.concatenate([low+44*v for v in range(3)]); UI=[np.arange(s,44)+44*v for v in range(3)]
sdz=np.sqrt(np.stack([np.diag(c) for c in C])); fl=lambda x:x.reshape(len(x),132)
def ridge(Sxx,Sxy,l): d=np.sqrt(np.diag(Sxx)); return (np.linalg.solve(Sxx/np.outer(d,d)+l*np.eye(len(d)),Sxy/d[:,None])/d[:,None]).T
B1=[[C[k][s-1+44*v,UI[v]]/C[k][s-1+44*v,s-1+44*v] for v in range(3)] for k in range(3)]           # (a) own variable, one level, by zone
Cg=np.tensordot(z["n"]/z["n"].sum(),C,1); Bg=[Cg[s-1+44*v,UI[v]]/Cg[s-1+44*v,s-1+44*v] for v in range(3)]
Bk=[[ridge(C[k][np.ix_(LI,LI)],C[k][np.ix_(LI,UI[v])],.05) for v in range(3)] for k in range(3)]   # (d)
P=np.zeros((44,3)); P[(H>=1000)&(H<5000),0]=1; P[(H>=5000)&(H<11000),1]=1; P[s-1,2]=1; P/=P.sum(0)
def kr(x,k,v): return fl(x)[:,LI]@Bk[k][v].T
def build(uv,T,src,mode=None,lam=False):
    """uv: none|a_g|a|d ; T: none|a_g|a|d|b (balloon 3-predictor gain replaces B)|dE (B + E from src)"""
    o=np.empty((n,3,nu))
    for v in range(3):
        m=T if v==2 else uv
        for k in range(3):
            q=zi==k; dl=Rd[q]-a[q]; au=a[q][:,v,s:]
            if m=="now": o[q,v]=N[q][:,v,s:]; continue
            if m=="none": o[q,v]=au; continue
            if m in("a_g","a"): o[q,v]=au+(Bg[v] if m=="a_g" else B1[k][v])*dl[:,v,s-1:s]; continue
            if m=="d": o[q,v]=au+kr(dl,k,v); continue
            f=q&fit; X=src[f][:,v]@P; Y=R[f][:,v,s:]
            if m=="b":
                Go=ridge(X.T@X,X.T@Y,1e-3); S=P.T@C[k][88:,88:]@P; Gm=ridge(S,P.T@C[k][88:,88:][:,s:],1e-3); inn=au-(a[q][:,v]@P)@Gm.T; prd=(Rd[q][:,v]@P)@Go.T
            else:
                E=ridge(X.T@X,X.T@(Y-kr(src[f],k,v)),1e-3); inn=au-kr(a[q],k,v); prd=kr(Rd[q],k,v)+(Rd[q][:,v]@P)@E.T
            L=1.
            if lam:   # shrink the innovation so that total variance = the base's own (fit years only)
                pf=(kr(Rd[f],k,v)+(Rd[f][:,v]@P)@E.T) if m=="dE" else (Rd[f][:,v]@P)@Go.T
                fa=a[f][:,v,s:]-(kr(a[f],k,v) if m=="dE" else (a[f][:,v]@P)@Gm.T); L=np.sqrt(np.clip((C[k][UI[v],UI[v]]-pf.var(0))/fa.var(0),.3,1))
            o[q,v]=L*inn+prd
    x=Rd.copy(); x[:,:,s:]=o; return x
def pick(K):
    lo,hi=(H>=5000)&(H<9000),H>=15000; f=lambda x,m:x[...,2,:][...,m].mean(-1); x=Rd.copy(); sg=sdz[zi][:,88:]
    r=f(R/z["sd"],lo); rd=f(Rd/z["sd"],lo); u=np.zeros(n)
    for k in range(3):
        q=zi==k; rho=np.corrcoef(r[q&fit],f(R/z["sd"],hi)[q&fit])[0,1]; sc=rho*(rd[q]-rd[q].mean())/rd[q].std()+np.sqrt(1-rho**2)*rng.standard_normal(q.sum()); u[q]=np.argsort(np.argsort(sc))/q.sum()
    o=np.argsort(f(A[:,:K]/z["sd"][:,None],hi),1); p=A[np.arange(n),o[np.arange(n),(u*K).astype(int)]]
    x[:,:,s:]=p[:,:,s:]+w*(Rd-p)[:,:,s-1:s]; return x
arms={"data t":R,"data t+dep":Rd,"base draw":a,"now":N,"(a) global":build("a_g","a_g",0),"(a) zone":build("a","a",0),"(b) T, uv now":build("now","b",R),"(b) lam, uv (a)":build("a","b",R,lam=True),
 "(c) K=8":pick(8),"(d) kriged":build("d","d",0),"(d)+E":build("d","dE",R),"(d)+E lam":build("d","dE",R,lam=True),"(d)+E lam fit dep":build("d","dE",Rd,lam=True)}
B=lambda x,l,h:x[...,(H>=l)&(H<h)].mean(-1); cor=lambda p,q:np.corrcoef(p,q)[0,1]
def laycor(x,q): F=np.concatenate([B(x[q]/sdz[zi][q].reshape(-1,3,44),l,h) for l,h in((1000,5000),(5000,11000),(12000,15000),(15000,18001))],1); return np.corrcoef(F.T)
J=[int(np.argmin(abs(H-h))) for h in(12000,13000,14000,15000,17000,18000)]; hd=("| spread / base draw at 12 13 14 15 17 18 km")
for nm,q in(("all",te),("0-30",te&(zi==0)),("30-50",te&(zi==1)),(">50",te&(zi==2))):
    print(f"\n== {nm} n={q.sum()}  cor5-11x12-18 u v T | T 1-5x12-18 | T10.5x18 | 12x12 layer-corr rms gap to data t, t+dep | step sd at 11 / 11.5 km vs data u v T {hd}")
    v0=np.sqrt((C[zi[q]][:,range(132),range(132)]).mean(0)).reshape(3,44)
    for k,x in arms.items():
        y=x[q]; g=" ".join(f"{cor(B(y[:,v],5e3,11e3),B(y[:,v],12e3,18001)):+.2f}" for v in range(3)); lc=laycor(x,q); iu=np.triu_indices(12,1)
        st=" ".join(f"{np.std(y[:,v,j]-y[:,v,j-1])/np.std(R[q][:,v,j]-R[q][:,v,j-1]):.2f}" for v in range(3) for j in(s,s+1))
        sp=" ; ".join(V[v]+" "+" ".join(f"{np.sqrt((y[:,v,j]**2).mean())/v0[v,j]:.2f}" for j in J) for v in range(3))
        print(f"{k:18s} {g} | {cor(B(y[:,2],1e3,5e3),B(y[:,2],12e3,18001)):+.2f} | {cor(y[:,2,s-1],y[:,2,43]):+.2f} | {np.sqrt(((lc-laycor(R,q))[iu]**2).mean()):.3f} {np.sqrt(((lc-laycor(Rd,q))[iu]**2).mean()):.3f} | {st} | {sp}")

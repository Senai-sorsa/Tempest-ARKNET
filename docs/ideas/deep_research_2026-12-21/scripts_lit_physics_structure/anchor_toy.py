"""Can the anchor draw be made coherent without retraining the anchor? Uses released members as a stand-in for K anchor draws of the row.
Target now = data below the seam + a random draw above (shift fading over 4.5 km). Alternative = pick, among K draws, by regression of upper T on the row's own tropospheric residual.
Prints corr(residual 5-9 km, residual 15-18 km) of the target, and the margin of the chosen draw. <= 2021 only."""
import csv, numpy as np
R="data/kit/rebuild/"; t=np.load(R+"b5_truth.npz"); m=np.load(R+"b5_lr4nf4k_msw3b.npz"); meta={r["case"]:r for r in csv.DictReader(open(R+"b5_cases.csv"))}
it={c:i for i,c in enumerate(t["case"])}; ix=[it[c] for c in m["case"]]; lat=np.array([float(meta[c]["lat"]) for c in m["case"]]); yr=np.array([int(meta[c]["year"]) for c in m["case"]])
assert yr.max()<=2021
H=np.array([10,50,100,150,200,300,500,750,1000,1250,1500]+list(range(2000,18001,500)),float)
Y=t["T"][ix].astype(float); X=m["T"].astype(float); ok=np.isfinite(Y).all(1); Y,X,lat=Y[ok],X[ok],lat[ok]
mu,sd=X.mean(1),X.std(1); r=(Y-mu)/sd; z=(X-mu[:,None])/sd[:,None]; rg=np.random.default_rng(0)
s=np.argmax(H>=11000); w=np.clip(1-(H-H[s])/4500,0,1)*(H>=H[s]); lo=(H>=5000)&(H<9000); hi=(H>=15000)
def corr(a,b): return np.corrcoef(a[:,lo].mean(1),b[:,hi].mean(1))[0,1]
sh=lambda d:w*((Y-mu)[:,s-1]-d[:,s-1])[:,None]
for nm,q in (("NH",lat>25),("trop",abs(lat)<=25),("SH",lat<-25)):
    out=[corr(r[q],r[q])]
    for K in (1,4,8,16):
        cs=[];sds=[]
        for rep in range(10):
            # target rank: data's own upper residual is regressed on the lower residual; a normal score with that correlation picks the draw
            a=r[:,lo].mean(1); a=(a-a[q].mean())/a[q].std(); rho=out[0]
            sc=rho*a+np.sqrt(1-rho**2)*rg.standard_normal(len(a)); u=np.argsort(np.argsort(sc[q]))/q.sum()
            U=np.zeros(len(a)); U[q]=u
            idx=np.argsort(rg.random((len(z),z.shape[1])),1)[:,:K]; c=np.take_along_axis(z,idx[...,None],1)
            o=np.argsort(c[...,hi].mean(-1),1); k=o[np.arange(len(z)),np.minimum((U*K).astype(int),K-1)]
            d=c[np.arange(len(z)),k]*sd; T=np.where(H>=H[s],d+sh(d),Y-mu)/sd
            cs.append(corr(T[q],T[q])); sds.append(T[q][:,hi].std())
        out+= [np.mean(cs),np.mean(sds)]
    print(nm,"data corr %.2f | K=1 (now) %.2f sd %.2f | K=4 %.2f sd %.2f | K=8 %.2f sd %.2f | K=16 %.2f sd %.2f"%tuple(out))

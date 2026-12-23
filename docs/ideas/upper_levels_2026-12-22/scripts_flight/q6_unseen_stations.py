import sys; sys.argv=["x"]
exec(open("docs/ideas/upper_levels_2026-12-22/scripts_flight/q6_real_pieces.py", encoding="utf8").read().split('\nif __name__')[0])
def sids(ys):
    A=[]
    for f in sorted(glob.glob("data/kit/rebuild/gx21_raw_t/*.npz")):
        z=np.load(f); X=z["X"]; ok=np.isin(z["year"],ys)&np.isfinite(X).all((1,2))&(z["dz"]<12); A.append(z["sid"][ok] if "sid" in z.files else np.full(ok.sum(),f))
    return np.concatenate(A).astype(str)
X,la,mo=load([2017,2018]); a=sids([2017,2018]); Y,yl,ym=load([2019]); b=sids([2019]); st=np.unique(np.r_[a,b]); print(len(st),"stations; shared",len(np.intersect1d(a,b)))
half=st[np.random.default_rng(0).permutation(len(st))]
for q in (half[::2],half[1::2]):
    i=~np.isin(a,q); j=np.isin(b,q); print("library from other stations",i.sum(),"test",j.sum()); P=library(X[i],la[i]); y=Y[j]; run6(P,y,yl[j],6,10,tst(y[:,0],y[:,1],y[:,2]))

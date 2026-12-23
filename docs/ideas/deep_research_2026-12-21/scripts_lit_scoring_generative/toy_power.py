"""Synthetic only. Per-case detectability (mean/sd of score difference wrong-minus-true; n for z=2 = (2/ratio)^2) of each score for typical generator errors.
44 levels, two correlated blocks, heteroscedastic, t4 scale mixture. Low values = the loss barely sees the error."""
import numpy as np
rng = np.random.default_rng(0); D, m, n = 44, 24, 6000; z = np.arange(D)
def corr(rng_=8., cross=.6, rough=0.02):
    K = np.exp(-(np.abs(z[:,None]-z)/rng_)**1.5); b = z < 26; K = np.where(b[:,None]!=b, K*cross + 0*K, K); w_, V = np.linalg.eigh(K); K = (V*np.maximum(w_,1e-6))@V.T
    K = K + rough*np.eye(D); s = np.sqrt(np.diag(K)); return K/s/s[:,None]
def draw(L, sd, k, nu, sc=1.):
    g = rng.standard_normal((n,k,D))@L.T; 
    if nu: g = g*np.sqrt((nu-2)/rng.chisquare(nu,(n,k,1)))
    return (sc*sd[:,None]*g).astype("f4")
sd = np.exp(.4*rng.standard_normal((n,1)))*(1+z/44)[None]
L0 = np.linalg.cholesky(corr()); W = np.linalg.inv(L0)/(1+z/44)
y = draw(L0, sd, 1, 4)[:,0]; T = {}
iu = np.triu_indices(D,1); vw = 1/np.abs(iu[0]-iu[1])
def crps(x, y): 
    s = np.sort(x,1); c = (2*np.arange(1,m+1)-m-1)[None,:,None]; return (np.abs(x-y[:,None]).mean(1)-(s*c).sum(1)/(m*(m-1))).mean(1)
def es(x, y):
    q = (x**2).sum(-1); G = q[:,:,None]+q[:,None]-2*x@x.transpose(0,2,1); return np.linalg.norm(x-y[:,None],axis=-1).mean(1)-.5*np.sqrt(np.maximum(G,0)*(1-np.eye(m))).sum((1,2))/(m*(m-1))
def vs(x, y):
    o = np.empty(n)
    for a in range(0,n,500):
        X, Yy = x[a:a+500], y[a:a+500]; p = np.sqrt(np.abs(X[...,iu[0]]-X[...,iu[1]])); mu = p.mean(1); d = (np.sqrt(np.abs(Yy[:,iu[0]]-Yy[:,iu[1]]))-mu)
        o[a:a+500] = ((d**2 - p.var(1,ddof=1)/m)*vw).mean(1)
    return o
F = {"CRPS": crps, "step CRPS": lambda x,y: crps(np.diff(x,axis=-1),np.diff(y,axis=-1)), "ES": es, "whitened CRPS": lambda x,y: crps(x@W.T.astype("f4"),y@W.T.astype("f4")), "whitened ES": lambda x,y: es(x@W.T.astype("f4"),y@W.T.astype("f4")), "variogram": vs}
arms = {"range 8->6": (corr(6.),4,1), "range 8->10": (corr(10.),4,1), "coupling .6->.2": (corr(cross=.2),4,1), "white noise .02->.05": (corr(rough=.05),4,1), "gaussian tails": (corr(),0,1), "spread x0.9": (corr(),4,.9)}
base = draw(L0, sd, m, 4); s0 = {k: f(base,y) for k,f in F.items()}
print("n cases needed for z=2 (paired, single obs per case)"); print(" "*22+"  ".join(f"{k:>13}" for k in F))
for a,(K,nu,sc) in arms.items():
    x = draw(np.linalg.cholesky(K), sd, m, nu, sc); o = []
    for k,f in F.items():
        d = f(x,y)-s0[k]; r = d.mean()/d.std(); o.append(f"{(2/r)**2:9.0f}{'+' if r>0 else '-'}(z{r*n**.5:+.1f})"[:16])
    print(f"{a:22}"+"  ".join(f"{q:>13}" for q in o), flush=True)
# pooled (batch) residual moment for the same errors: standardised by the members' own sd, block-mean product; z on n cases, no per-case score
def pooled(x,y,f):
    m_=x.mean(1); r=(y-m_)/x.std(1,ddof=1)/np.sqrt(1+1/m); return f(r)
blk=lambda r: r[:,:26].mean(1)*r[:,26:].mean(1); adj=lambda r: (r[:,:-6]*r[:,6:]).mean(1); sprd=lambda r:(r**2).mean(1)
print("pooled moments: n for z=2")
for a,(K,nu,sc) in arms.items():
    x=draw(np.linalg.cholesky(K),sd,m,nu,sc); out=[]
    for nm,f in (("cross-block",blk),("lag-6",adj),("spread",sprd)):
        tr=pooled(x,y,f); i=x[:,0]; oth=x[:,1:]; q=(i-oth.mean(1))/oth.std(1,ddof=1)/np.sqrt(1+1/(m-1)); d=tr-f(q); r=d.mean()/d.std(); out.append(f"{nm} {(2/r)**2:.0f} (z{r*n**.5:+.1f})")
    print(f"{a:22}"+"  ".join(out),flush=True)

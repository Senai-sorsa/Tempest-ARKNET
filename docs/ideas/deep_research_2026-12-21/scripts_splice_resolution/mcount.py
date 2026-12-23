"""How many base draws does the row mean m need? T two-gain splice with m from the first M draws; and lam/gain stability by fit period."""
import numpy as np,sys
from tempest.generator.train import HEIGHTS
z=np.load(sys.argv[1]); H=np.asarray(HEIGHTS,float); s=int(np.searchsorted(H,11000.)); yr=z["year"]; zi=np.digitize(abs(z["lat"]),[30,50]); C=z["C"][:,88:,88:]
P=np.zeros((44,3)); P[(H>=1000)&(H<5000),0]=1; P[(H>=5000)&(H<11000),1]=1; P[s-1,2]=1; P/=P.sum(0)
mu,dr,t,td=z["mu"][:,2],z["dr"][:,:,2],z["t"][:,2],z["td"][:,2]
def rdg(S,X,l=1e-3): d=np.sqrt(np.diag(S)); return (np.linalg.solve(S/np.outer(d,d)+l*np.eye(3),X/d[:,None])/d[:,None]).T
def fit(q,k):
    X=(t-mu)[q&(zi==k)]; p=X@P; Go=rdg(p.T@p,p.T@X[:,s:]); Gb=rdg(P.T@C[k]@P,P.T@C[k][:,s:]); pv=np.einsum("ij,jk,ik->i",Go,np.cov(p.T,bias=True)+np.outer(p.mean(0),p.mean(0)),Go)
    iv=np.diag(C[k])[s:]-np.einsum("ij,jk,ik->i",Gb,P.T@C[k]@P,Gb); return Go,Gb,np.sqrt(np.clip((np.diag(C[k])[s:]-pv)/iv,.3,1))
F={k:fit(yr<=2010,k) for k in range(3)}; te=yr>=2011
for M in (2,4,8,15,"96"):
    o=[]
    for k in range(3):
        q=te&(zi==k); Go,Gb,L=F[k]; a=dr[q,0]; m=mu[q] if M=="96" else dr[q,1:1+M].mean(1); up=m[:,s:]+L*(a[:,s:]-m[:,s:]-((a-m)@P)@Gb.T)+((td[q]-m)@P)@Go.T
        r=up-mu[q][:,s:]; lo=(td[q]-mu[q])[:,(H>=5000)&(H<11000)].mean(1); v0=np.sqrt(np.diag(C[k])[s:]); jj=[int(np.argmin(abs(H-h)))-s for h in(12000,14000,17000,18000)]
        o.append(f"{np.corrcoef(lo,r[:,H[s:]>=12000].mean(1))[0,1]:+.2f} sd "+" ".join(f"{np.sqrt((r[:,j]**2).mean())/v0[j]:.2f}" for j in jj))
    print("M",M,"| corr 5-11x12-18, sd/base 12 14 17 18 by zone:"," | ".join(o))
for k in range(3):
    a,b=fit(yr<=2010,k),fit(yr>=2011,k)
    for nm,g in(("<=2010",a),(">=2011",b)): print("zone",k,nm,"G_obs at 12/14/17 km (T1-5, T5-11, T10.5):",np.round(g[0][[2,6,12]],2).tolist() if H[s+2]==12000 else np.round(g[0][::4],2).tolist(),"lam",np.round(g[2][::3],2))

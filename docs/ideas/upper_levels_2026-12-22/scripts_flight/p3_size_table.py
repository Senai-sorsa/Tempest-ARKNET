import sys,numpy as np
S=sys.argv[1]
def cr(q,t):
    n=q.shape[1]; s=np.sort(q,1); return abs(q-t[:,None]).mean()-(s*(2*np.arange(1,n+1)-n-1)).sum()/n/(n-1)/len(q)
def dif(d,a,iv,ih): x=d[a][:,:,iv,:,ih].astype(float); return x[:,1]-x[:,0]
for k in "DLS":
    F=dict(np.load(f"{S}/p2f_{k}.npz"));J=dict(np.load(f"{S}/p2j_{k}.npz"))
    for iv in range(F["Y"].shape[2]):
        for ih in range(F["Y"].shape[3]):
            o="";
            for nm,d in (("fit",F),("dev",J)):
                t=d["Y"][:,1,iv,ih]-d["Y"][:,0,iv,ih]; a,b=dif(d,"off",iv,ih),dif(d,"on",iv,ih); va,vb=a.var(1,ddof=1).mean(),b.var(1,ddof=1).mean(); m=((t-b.mean(1))**2).mean()
                f=np.clip((vb-m)/(vb-va),0,1); c0=cr(a,t); r=[]
                for g in (0,.25,.5,.75):  # normal blend of the two about the 'on' mean difference: same variance as the mixed kernel
                    s=np.sqrt((g*a.var(1,ddof=1)+(1-g)*b.var(1,ddof=1))/b.var(1,ddof=1)); q=b.mean(1)[:,None]+(b-b.mean(1)[:,None])*s[:,None]; r.append(100*(cr(q,t)/c0-1))
                o+=f" {nm}: size off {np.sqrt(va/m):.2f} on {np.sqrt(vb/m):.2f} f(size) {f:.2f} CRPS f0/.25/.5/.75 "+"/".join(f"{x:+.1f}" for x in r)+" |"
            print(k,"uvT"[iv] if k!="S" else "T",ih,o)

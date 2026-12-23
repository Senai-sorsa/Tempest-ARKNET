import numpy as np, tempest_arknet.api as a, inspect
print(inspect.signature(a.LaunchSite))
G=9.80665;R=6356766.
for la,lo,w in ((40.,-105.,"2023-01-15 18:00"),(5.,-52.,"2023-07-10 12:00"),(65.,25.,"2022-03-05 00:00")):
    s=a.LaunchSite(lat=la,lon=lo,elev_m=100.) if 'name' not in inspect.signature(a.LaunchSite).parameters else a.LaunchSite("x",la,lo,100.)
    m=a.monte_carlo(s,w,"UTC",n=100,seed=3,top_m=80000.,step_m=250.,mode="climate") if 0 else a.monte_carlo(s,w,"UTC",n=100,seed=3,top_m=80000.,step_m=250.,obs=False)
    z=None
    r=m.run_profile(0); zc=[c for c in r.columns if c.startswith("alt")][0]; z=r[zc].to_numpy(float)
    T,p,rho,u,v=[m.values(c).reshape(m.n,-1) for c in ("temp","p","rho","u","v")]
    if T.min()<100: T=T+273.15
    print(la,"rows",z[0],z[-1],len(z),"finite",all(np.isfinite(x).all() for x in (T,p,rho,u,v)),"p falls",(np.diff(p,axis=1)<0).all(),"rho falls >1km",(np.diff(rho[:,z>1200],axis=1)<0).mean())
    lp=np.log(p); zm=(z[1:]+z[:-1])/2; h=np.diff(lp,axis=1)+G*(R/(R+zm))**2*np.diff(z)/(287.05*(T[:,1:]+T[:,:-1])/2)
    print(" hydrostatic resid max by band",{b:float(np.abs(h[:,(zm>=b[0])&(zm<b[1])]).max().round(5)) for b in ((0,18000),(18000,34000),(34000,70000),(70000,80000))})
    pg=p/(287.05*T)/rho if p.max()>2000 else 100*p/(287.05*T)/rho
    print(" gas law ratio",pg.min().round(4),pg.max().round(4))
    for name,x in (("T",T),("u",u),("v",v)):
        d=np.abs(np.diff(x,axis=1)); q=[]
        for k in (18100,34100,36100,70000,76000):
            j=np.abs(zm-k)<=375; n=(np.abs(zm-k)<=3000)&~j
            q.append(f"{k/1000:.0f}km {d[:,j].max(1).mean():.2f}/{np.quantile(d[:,n],.95):.2f}")
        print(" ",name,"step at join (mean of largest) / nearby 95 %:"," ".join(q))
        i=lambda k:np.argmin(abs(z-k)); c=lambda A,B:np.corrcoef(x[:,i(A)],x[:,i(B)])[0,1]
        print("    member likeness 3 km across: 16.5-19.5 %.2f, 32.5-35.5 %.2f | within: 13-16 %.2f, 25-28 %.2f, 45-48 %.2f"%(c(16500,19500),c(32500,35500),c(13000,16000),c(25000,28000),c(45000,48000)))
print(m.info if hasattr(m,"info") else "")

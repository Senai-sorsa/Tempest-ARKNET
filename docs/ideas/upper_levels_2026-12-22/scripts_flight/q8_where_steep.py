import sys
src=open("docs/ideas/upper_levels_2026-12-22/scripts_flight/q8_clean_library.py",encoding="utf8").read().split("\nj = MODE")[0]; sys.argv=["x","test"]; exec(src)
P=library(*clean([2017])); Y,yl,ym=load([2018]); D=draw6(P,Y,yl,np.random.default_rng(5),15); D=D[0] if isinstance(D,tuple) else D
def st(X): return -(X[:,2,1004:]-X[:,2,999:-5])/5*100>12
Xl,_=clean([2017]); k=np.arange(999,1795); node=set(int(i) for i in IX); cross=np.array([any(a<n<a+5 for n in node) for a in k])
Dn=D if abs(D[0,2]).mean()>100 else D+Y*0
for nm,X in (("library",Xl),("real 2018",Y),("made",Dn)):
    s=st(X); print(nm,X.shape,"all",s.mean().round(5),"inside",s[:,~cross].mean().round(5),"across a model height",s[:,cross].mean().round(5),"share of flights",(s.any(1)).mean().round(3))
g=lambda X:-np.diff(X[:,2][:,IX],axis=1)/np.diff(IX)*100
for nm,X in (("library",Xl),("real 2018",Y)): q=g(X)[:,-16:]; print(nm,"segments 10-18 km steeper than 8 K/km:",(q>8).mean().round(4),"9:",(q>9).mean().round(4))

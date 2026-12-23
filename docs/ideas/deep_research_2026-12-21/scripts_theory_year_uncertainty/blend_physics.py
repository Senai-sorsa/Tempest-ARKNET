"""Share of member layers steeper than -9.8 K/km above 10 km, before / after the 0.5 base blend (ramp 11-14 km), and the b5-independent size of the change. Read only."""
import numpy as np, pandas as pd, sys
sys.path[:0]=[".","scripts/global"]
import earthgram_global as EG
H=np.asarray(EG.heights()).astype(float); K="data/kit/rebuild/"; k=(pd.read_csv(K+"dev_cases.csv").year<=2023).to_numpy(); g=lambda n:np.load(K+n+".npz")["T"][k].astype(float)
x=g("lr4nf4k_msw3a_lqm70s50_sshigh_uv"); o=g("i5e_base"); tr=np.take_along_axis(np.sort(o,1),x.argsort(1).argsort(1),1); z=x+.5*np.clip((H-11000)/3000,0,1)*(tr-x)
L=H[1:]>10000
for n,a in (("stack",x),("blend",z),("base",o)): G=np.diff(a,axis=2)/np.diff(H)*1000; print(n,"unstable share %.4f%%"%(100*(G[:,:,L]<-9.8).mean()))
print("identical below 11 km",np.array_equal(x[:,:,H<=11000],z[:,:,H<=11000]))

"""DEV T spread (member sd) and error/spread ratio at 14/16/17/18 km for every bench arm; read only."""
import numpy as np, pandas as pd, glob, os, sys
sys.path[:0]=[".","scripts/global"]
import earthgram_global as EG
H=np.asarray(EG.heights()); K="data/kit/rebuild/"
L=[int(np.argmin(abs(H-z))) for z in (5000,11000,12000,13000,14000,15000,16000,17000,18000)]
print("levels",H[L]); t=np.load(K+"dev_truth.npz"); cs=pd.read_csv(K+"dev_cases.csv"); keep=(cs.year<=2023).to_numpy(); y=t["T"][:,L].astype(float)
import re
pat=sys.argv[1]
for f in sorted(glob.glob(K+"*.npz"),key=os.path.getmtime):
    n=os.path.basename(f)[:-4]
    if not re.fullmatch(pat,n): continue
    z=np.load(f)
    if "case" not in z or len(z["case"])!=len(t["case"]) or list(z["case"])!=list(t["case"]): continue
    x=z["T"][:,:,L].astype(np.float32); e=y-x.mean(1); v=x.var(1,ddof=1); ok=np.isfinite(e)&keep[:,None]
    e=np.where(ok,e,np.nan); v=np.where(ok,v,np.nan); M=x.shape[1]
    print(f"{n:30s} sd"," ".join(f"{a:4.2f}" for a in np.sqrt(np.nanmean(v,0)))," rmse"," ".join(f"{a:4.2f}" for a in np.sqrt(np.nanmean(e**2,0)))," ratio"," ".join(f"{a:4.2f}" for a in np.sqrt(np.nanmean(e**2,0)/np.nanmean(v*(1+1/M),0))),flush=True)

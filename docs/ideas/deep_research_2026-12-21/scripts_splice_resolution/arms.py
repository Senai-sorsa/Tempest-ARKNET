"""T/u spread aloft (DEV 2022-23, read-only) for every local fine-tune arm with a saved bench, beside its training settings. 2024 rows are dropped by case id."""
import os, glob, numpy as np, pandas as pd, torch
K="data/kit/rebuild/"; c=pd.read_csv(K+"dev_cases.csv"); c=c[c.year<=2023]; ids=c.case.to_numpy(); assert c.year.max()<=2023
from tempest.profiles.to_heights import HEIGHTS; H=np.asarray(HEIGHTS,float); J=[int(np.argmin(abs(H-z))) for z in (12000,14000,16000,17000,18000)]
def g(z,v):
    i=pd.Series(range(len(z["case"])),index=z["case"]).reindex(ids); assert i.notna().all(); return z[v][i.to_numpy(int)]
tr=np.load(K+"dev_truth.npz",allow_pickle=True); Y={v:g(tr,v)[:,J] for v in "uT"}
rows=[]
for f in ["i5e_base"]+sorted(os.path.basename(p)[:-4] for p in glob.glob(K+"gxs_*.npz"))+["gx22le_s100","gx23_s300","gx22h_ssruv_s100","gx22k_tfade3_s100","i5e_ft","ra78h_tz1k","sb4_ee"]:
    m=f"models/rebuild/{f}.pt"
    if not (os.path.exists(K+f+".npz") and os.path.exists(m)): continue
    try:
        z=np.load(K+f+".npz",allow_pickle=True); r={"arm":f}
        for v in "uT":
            x=g(z,v)[:,:,J].astype(float); s2=np.nanmean(x.var(1,ddof=1),0); e2=np.nanmean((Y[v]-x.mean(1))**2,0)
            if v=="T": r.update({f"Tsd{int(H[j]/1e3)}":s for j,s in zip(J,np.sqrt(s2))}); r["T_r14"],r["T_r17"]=np.sqrt(e2/s2/1.01)[[1,3]]; r["T_rmse17"]=np.sqrt(e2[3])
            else: r["usd17"]=np.sqrt(s2[3]); r["u_r17"]=np.sqrt(e2/s2/1.01)[3]
    except Exception as e: print("skip",f,type(e).__name__,e); continue
    q=torch.load(m,map_location="cpu",weights_only=True); q=q.get("members",[q])[0]["cfg"]
    for k in ("lr","steps","batch","m","ema_decay","ssr_weight","cross_corr_weight","step_weight","derived_weight","ft_anchor_taper","ft_anchor_zmin","init"): r[k]=q.get(k)
    r["fade"]=str(q.get("ft_anchor_fade") or ""); r["init"]=os.path.basename(str(r["init"])).replace(".pt",""); r["Tdep"]=(q.get("depart_var_scale") or {}).get("T"); rows.append(r)
d=pd.DataFrame(rows).sort_values("Tsd17"); pd.set_option("display.width",330,"display.max_rows",300,"display.max_columns",50); print(d.round(4).to_string(index=False))

"""Snapshots and the final file hold the EMA weights (decay d, constant). EMA(b) = d^(b-a) EMA(a) + (1-d^(b-a)) * (weighted mean of the raw weights over steps a+1..b).
So the raw-weight mean of a window follows from two saved files, without any training. Writes the three window means to the scratchpad folder argv[1]."""
import torch,sys,copy
f="models/rebuild/gxs_lr4nf4ksn_s100"; L=lambda n:torch.load(n,map_location="cpu",weights_only=True); X={2500:L(f+"_step2500.pt"),3000:L(f+"_step3000.pt"),3500:L(f+"_step3500.pt"),4000:L(f+".pt")}
c=X[4000]["members"][0]["cfg"]; d=c["ema_decay"]; print({k:c.get(k) for k in("ema_decay","ema_warmup","lr","steps","keep_last","eval_every","snapshot_steps","noise_t_head")},"last history",X[4000]["members"][0]["history"][-1])
for a,b in((2500,3000),(3000,3500),(3500,4000)):
    k=d**(b-a); o=copy.deepcopy(X[b]); num=den=0.
    for m,ma in zip(o["members"],X[a]["members"]):
        for n,v in m["state"].items():
            if v.is_floating_point():
                va=ma["state"][n]; r=(v.double()-k*va.double())/(1-k); num+=float(((r-v)**2).sum()); den+=float((v.double()**2).sum()); m["state"][n]=r.to(v.dtype)
    torch.save(o,f"{sys.argv[1]}/raw_{a}_{b}.pt"); print(a,b,"decay over window",round(k,4),"relative weight change raw vs EMA",(num/den)**.5)

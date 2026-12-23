"""Ledger pairs with <=2 changed config keys: mean change (%) over the 12 crps cells, and biggest single cells."""
import json,os,collections,statistics as st
os.chdir(r".")
R=[json.loads(l) for l in open("docs/results/evidence/ledger.jsonl",encoding="utf8")]
rows=[]
for r in R:
    d={k:v for k,v in (r["config_diff"] or {}).items() if k not in("seed","keep_last")}
    c={k:v[0]*100 for k,v in r["cells"].items() if k.startswith("crps")}
    if r["n"]!=1056 or len(c)<12 or not 1<=len(d)<=2 or r["kind"] in("ref","seed"): continue
    big=sorted(((v[0]*100,k) for k,v in r["cells"].items() if v[3]!="tie"),key=lambda x:-abs(x[0]))[:3]
    rows.append((sum(c.values())/12,r["first"][:10],r["base"],r["variant"],r["kind"],",".join(d)," ".join(f"{k}:{v:+.1f}" for v,k in big)))
rows.sort()
f=lambda o:print("%+.2f %s %s -> %s [%s] {%s} | %s"%o)
print(len(rows)); [f(o) for o in rows[:22]]; print("--- worst"); [f(o) for o in rows[-12:]]
m=[o[0] for o in rows]; print("median %.2f; |mean|<0.3: %d; <-0.5: %d; >0.5: %d"%(st.median(m),sum(abs(x)<.3 for x in m),sum(x<-.5 for x in m),sum(x>.5 for x in m)))

"""Per-variable validation CRPS and spread/skill along fine-tunes (block validation in the train logs, <= 2021). Repo root."""
import re, sys, numpy as np, glob
S = re.compile(r"member (\d+)\s+step\s+(\d+)\s+train ([\d.]+)\s+val ([\d.]+)")
P = re.compile(r"(\w+): crps ([\d.]+) ss ([\d.]+) bias ([+-][\d.]+)")
def parse(f):
    out, k = {}, None
    for l in open(f, encoding="utf-8", errors="replace"):
        if m := S.search(l): k = (int(m[1]), int(m[2])); out[k] = dict(train=float(m[3]), val=float(m[4]))
        elif "val by var" in l and k: out[k].update({a: (float(b), float(c)) for a, b, c, _ in P.findall(l)}); k = None
    return {k: v for k, v in out.items() if "u" in v}
for n in sys.argv[1:]:
    for f in glob.glob(f"data/kit/**/train_{n}.log", recursive=True)[:1]:
        o = parse(f)
        if not o: print(n, "no curve"); continue
        st = sorted({s for _, s in o}); vs = [v for v in ("u", "v", "T", "RH", "sfc") if v in next(iter(o.values()))]
        mean = lambda s, g: np.mean([g(o[k]) for k in o if k[1] == s])
        print(f"\n{n} ({len({m for m,_ in o})} members)\n  step    val | crps " + " ".join(f"{v:>6}" for v in vs) + " | ss " + " ".join(f"{v:>5}" for v in vs))
        for s in [st[i] for i in sorted({0, 1, 3, len(st)//2, len(st)-1}) if i < len(st)]:
            print(f"  {s:5d} {mean(s, lambda r: r['val']):.4f} |      " + " ".join(f"{mean(s, lambda r: r[v][0]):.4f}" for v in vs) + " |    " + " ".join(f"{mean(s, lambda r: r[v][1]):5.3f}" for v in vs))
        a, b = st[0], st[-1]; print("  change % " + "  ".join(f"{v} {100*(mean(b, lambda r: r[v][0])/mean(a, lambda r: r[v][0])-1):+.2f}" for v in vs))

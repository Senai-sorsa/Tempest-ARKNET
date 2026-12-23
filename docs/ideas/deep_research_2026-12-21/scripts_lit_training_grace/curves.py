"""Validation curves of the V3 fine-tune logs, member mean. Prints per run: dose = sum of lr over steps, and per-variable val CRPS at first / best / last check."""
import glob, os, re, numpy as np
pat = re.compile(r"step\s+(\d+)\s+train ([\d.]+)\s+val ([\d.]+)\s+lr ([\d.e+-]+)")
var = re.compile(r"(\w+): crps ([\d.]+) ss ([\d.]+)")
print(f"{'run':34s} steps  sum_lr | per variable: change % from first check to last, (best step) , last ss")
for f in sorted(glob.glob("data/kit/v3/gxs/train_*.log")):
    rows, st = {}, None
    for l in open(f, encoding="utf-8", errors="replace"):
        m = pat.search(l)
        if m: st, v, lr = int(m[1]), float(m[3]), float(m[4]); rows.setdefault(st, []).append({"val": (v, 0), "lr": (lr, 0)}); continue
        if "val by var" in l and st: rows[st][-1].update({a: (float(b), float(c)) for a, b, c in var.findall(l)})
    if len(rows) < 3: continue
    S = sorted(rows); g = lambda k, i=0: np.array([np.mean([r[k][i] for r in rows[s] if k in r]) for s in S])
    try:
        lr0 = max(g("lr")) ; dose = np.trapezoid(np.r_[lr0, g("lr")], np.r_[0, S])
        out = " ".join(f"{k} {100*(x[-1]/x[0]-1):+5.1f} ({S[int(x.argmin())]}) {g(k,1)[-1]:.2f}" for k in ("val", "u", "v", "T", "RH", "sfc") for x in [g(k)])
        print(f"{os.path.basename(f)[6:-4]:34s} {S[-1]:5d} {dose:6.3f} | {out}")
    except Exception as e: print(os.path.basename(f), "skipped:", repr(e)[:80])

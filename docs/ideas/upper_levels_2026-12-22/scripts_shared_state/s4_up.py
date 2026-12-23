"""Idea 4: carry the shared state to 36-76 km. Base = small copy of the F1a net (18-34 km column of an analysis -> T, U, V at 36-76 km, residual from relax), trained with
year blocks left out (MERRA-2 columns, 36 dates a year, 1991-2021). Its misses, squeezed to 8 shared shapes, go through the filter of s1_kf.py with one step per date (10 days).
State = misses of the whole globe on dates 10, 20, 30 days before; the judged column's own date is never used.

RULE (before the first run): PASS = U at 36-76 km at least 5 % better at 10 days delay, interval (years) above 0, no zone x variable worse by more than 1 %; and the T part must also hold on SABER
 (s4b). KILL = less than 2 % at 10 days. MERRA-2 T breaks in 2004-08 (new satellite), so blocks from 2005 on are also shown alone.
Usage: s4_up.py net <f...> | s4_up.py kf"""
import os, sys, time
import numpy as np
sys.path[:0] = [".", "scripts/global", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_strat_18_34")]
SS = os.environ["SS"]; CA = "data/kit/v3/f1a/cache"
from tempest.output import upper_f1a as uf
import f1a_train as ft
BL = [(1991, 1995), (1996, 2000), (2001, 2005), (2006, 2010), (2011, 2015), (2016, 2021)]
def load(per=250):
    """a random `per` columns per date and hour slot, all years <= 2021"""
    p = os.path.join(SS, "up_cols.npz")
    if not os.path.exists(p):
        out = []; R = np.random.default_rng(3)
        for y in range(1991, 2022):
            d, _ = ft.load(CA, (y, y)); g = d["mmdd"].astype(int) * 100 + d["hour"].astype(int); j = np.sort(np.concatenate([R.choice(q, min(per, len(q)), replace=False) for q in (np.flatnonzero(g == u) for u in np.unique(g))])); out.append({k: v[j] for k, v in d.items()}); print(y, len(g), len(j), flush=True)
        np.savez(p, **{k: np.concatenate([o[k] for o in out]) for k in out[0]})
    with np.load(p) as z: d = {k: z[k] for k in z.files}
    assert d["year"].max() <= 2021; return d
def blk(y): return np.select([(y >= a) & (y <= b) for a, b in BL], range(6))
if __name__ == "__main__":
    d = load(); f_ = blk(d["year"]); Yt = d["X"][:, :3][:, :, ft.OUT_K]; print("columns", len(f_), flush=True)
    if sys.argv[1] == "net":
        os.environ.setdefault("S34", ""); from nets import fit, torch
        torch.set_num_threads(4)
        for f in map(int, sys.argv[2:]):
            o = os.path.join(SS, f"up_{f}.npz")
            if os.path.exists(o): continue
            t0 = time.time(); tr = {k: v[f_ != f] for k, v in d.items()}; te = {k: v[f_ == f] for k, v in d.items()}; C = ft.build_clim(tr); g = lambda q: ft.features(C, q, time_feat="lst"); rx = ft.relax(C, te); p = fit(g(tr), (Yt[f_ != f] - ft.relax(C, tr)).reshape(-1, 63).astype("f4"), epochs=20, seed=f)
            if f == 5:                                             # satellite soundings 2016-2021 as extra truth for T (never fitted on)
                for kd in ("saber", "mls"):
                    P = [np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80", "cache2", f"{kd}_{y}.npz")) for y in range(2016, 2022)]; q = {k: np.concatenate([a[k] for a in P]) for k in P[0].files}; assert q["year"].max() <= 2021; m2, s2 = p(g(q)); np.savez(os.path.join(SS, f"up_{kd}.npz"), mu=(m2 + ft.relax(C, q).reshape(-1, 63)).astype("f4"), sd=s2, T=q["T"][:, 1:22], lat=q["lat"], lon=q["lon"], year=q["year"], doy=q["doy"])
            mu, sd = p(g(te)); np.savez(o, mu=(mu + rx.reshape(-1, 63)).astype("f4"), sd=sd); r = (Yt[f_ == f].reshape(-1, 63) - mu - rx.reshape(-1, 63)); print(f, len(mu), "rms by var", [round(float(np.sqrt(np.nanmean(r[:, 21 * v:21 * v + 21] ** 2))), 2) for v in range(3)], "rms z", round(float(np.sqrt(np.nanmean((r / sd) ** 2))), 2), f"{time.time() - t0:.0f}s", flush=True)

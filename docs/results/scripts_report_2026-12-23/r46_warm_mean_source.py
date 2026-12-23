"""Round 8: where does the warm mean at 20-30 km (r45) come from? (a) error by period and month; (b) the served 0-18 km model's own T error
near its top on the bench (2022-23, look only); (c) how fast the balloons themselves cooled 1995-2021. Arguments: served npz, r45 npz files."""
import sys, glob, os, time
import numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
zs = [dict(np.load(f)) for f in sys.argv[2:]]; Z = {k: np.concatenate([z[k] for z in zs]) for k in zs[0]}
e = Z["Y"] - Z["T"].mean(1); yr, al, mon = Z["yr"], abs(Z["lat"]), Z["mon"]
print("(a) balloon minus member mean, K, at 20 22 24 26 28 30 km")
for a, b in ((2012, 2014), (2015, 2017), (2018, 2019), (2020, 2021), (2022, 2022), (2023, 2023)):
    m = (yr >= a) & (yr <= b); print(f"  {a}-{b} n {int(m.sum()):4d}", np.round(e[m].mean(0), 2), "se", np.round(e[m].std(0)[[0, 5]] / m.sum() ** .5, 2))
for n, q in (("tropics", al < 23), ("23-50 N", (Z["lat"] >= 23) & (al < 50)), ("23-50 S", (Z["lat"] <= -23) & (al < 50)), ("50-90 N", Z["lat"] >= 50)):
    for tag, w in (("2012-21", yr < 2022), ("2022-23", yr >= 2022)):
        m = q & w
        if m.sum() > 15: print(f"  {n} {tag} n {int(m.sum()):4d}", np.round(e[m].mean(0), 2))
import rebuild_bench as RB, earthgram_global as EG
H = np.asarray(EG.heights(), float); c, y, *_ = RB.load(); c = c.reset_index(drop=True); yy = c.year.isin([2022, 2023]).to_numpy(); la = c.lat.abs().to_numpy()
j = [int(np.argmin(abs(H - h))) for h in (2000, 5000, 9000, 12000, 14000, 16000, 17000, 18000)]; K = lambda a: a + (273.15 if np.nanmedian(a) < 100 else 0)
print("(b) bench 2022-23, balloon minus member mean T, K, at m above ground", H[j].astype(int))
for tag, f in (("served", sys.argv[1]), ("recipe", "data/kit/rebuild/lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap.npz")):
    G = K(np.load(f)["T"][:, :, j].astype(float)); d = K(np.asarray(y["T"] if isinstance(y, dict) else y[:, 88:132], float))[:, j] - G.mean(1)
    for n, q in (("all", la < 91), ("0-23", la < 23), ("23-50", (la >= 23) & (la < 50)), ("50-90", la >= 50)):
        m = q & yy & np.isfinite(d).all(1); print(f"  {tag} {n:6s} n {int(m.sum()):4d}", np.round(d[m].mean(0), 2))
from tempest.geo import holdout
fs = sorted(glob.glob("data/igra_heights/*.npz")); np.random.default_rng(0).shuffle(fs); R = []; t0 = time.time()
while fs and time.time() - t0 < 45:
    f = fs.pop()
    if os.path.getsize(f) < 200000: continue
    z = dict(np.load(f)); la, lo = (float(np.ravel(z[k])[0]) for k in ("lat", "lon"))
    if np.any(holdout.locked_mask(np.array([la]), np.array([lo]))): continue
    t = pd.DatetimeIndex(z["time"]); w = (t.year >= 1995) & (t.year <= 2021); hh = np.asarray(z["heights"], float); k = [int(np.argmin(abs(hh - q))) for q in range(14000, 30001, 2000)]
    A = np.where(z["T"][w][:, k] > -9000, z["T"][w][:, k] / 10., np.nan); t = t[w]; g = t.month * 10 + t.hour // 12; D = pd.DataFrame(A); D -= D.groupby(g).transform("mean"); Y = D.groupby(np.asarray(t.year)).agg(["mean", "count"])
    r = []
    for q in range(len(k)):
        a = Y[q]; a = a[a["count"] >= 100]; r.append(np.polyfit(a.index, a["mean"], 1)[0] * 10 if len(a) >= 18 else np.nan)
    R.append([la, *r])
R = np.array(R); print("(c) balloons 1995-2021, K per 10 years, median over stations, at 14 16 .. 30 km")
for n, q in (("0-23", abs(R[:, 0]) < 23), ("23-50", (abs(R[:, 0]) >= 23) & (abs(R[:, 0]) < 50)), ("50-90", abs(R[:, 0]) >= 50)):
    print(f"  {n:6s} stations", np.isfinite(R[q][:, 1:]).sum(0), np.round(np.nanmedian(R[q][:, 1:], 0), 2))

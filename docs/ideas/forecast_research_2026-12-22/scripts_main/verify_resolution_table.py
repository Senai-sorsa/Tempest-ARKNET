"""Thinnest-layer table (math_signals.md s5), checked with separate code and on stations the table never saw.
Share = 1 - sum (balloon - forecast)^2 / sum (balloon - climatology)^2 for the difference across a layer (top minus bottom, bottoms every 500 m, 0.5-18 km), u, v, T.
Forecast = served mean + rep_bias. Climatology = place mean of ERA5 2021 + yearly wave per zone and hemisphere (ERA5 2021). Truth: 00/12 UTC balloons, no held-out station (asserted).
Table: per variable x zone x lead the thinnest layer (.5 1 2 3 4 6 km) from which on every thicker one has share >= .5, chosen on one half of the places in 2021, read on the OTHER half in 2022 (both ways round).
RULE (before the run): confirmed if at least 90 % of the promised cells have share >= .40 there; the table chosen on ERA5 the same way must do worse, else balloons are not needed.
Also reported: thinner by one step (is the table needlessly careful?), and how many promises have a lower 95 % bound >= .40 (valid times resampled). Limit: 2022 was already seen by the report."""
import os
src = open(os.path.join(os.path.dirname(__file__), "verify_places_balloons.py"), encoding="utf-8").read().split("\nD = {}")[0]
exec(src)
G = np.flatnonzero((H >= 500) & (H % 500 == 0)); assert (np.diff(H[G]) == 500).all(); DS = (1, 2, 4, 6, 8, 12); ZN = ("tropics", "middle", "polar"); P = {}
for y in (2021, 2022):
    c = F.load(y); v = c["valid"].astype("datetime64[h]"); assert (v.astype("datetime64[Y]").astype(int) + 1970 == y).all()
    era = c["obs"][..., :132]; ob = balloons(v, c["oro"])
    for n, k in enumerate(V): a = ob[..., n * 44:n * 44 + 44]; a[np.abs(a - era[..., n * 44:n * 44 + 44]) > MAXD[k]] = np.nan
    fc = era[:, None] + c["err"][..., :132] + c["mu"][..., :132] + t["rep_bias"][:132].astype(np.float32)
    w = (v - v.astype("datetime64[Y]")) / np.timedelta64(1, "D") * 2 * np.pi / 365.25
    P[y] = dict(ob=ob, era=era, fc=fc, X=np.c_[np.cos(w), np.sin(w)]); la = c["lat"]; print(y, "soundings", int(np.isfinite(ob).any(-1).sum()), flush=True)
Z = np.digitize(np.abs(la), [23.5, 60]); zh = Z + 3 * (la < 0); half = np.random.default_rng(7).permutation(400) % 2
m = np.nanmean(P[2021]["era"], 0); X = P[2021]["X"]; X0 = X.mean(0)
for y in P:
    cl = np.repeat(m[None], len(P[y]["X"]), 0)
    for q in np.unique(zh):
        i = zh == q; an = np.nan_to_num(np.nanmean((P[2021]["era"] - m)[:, i], 1)); cl[:, i] += ((P[y]["X"] - X0) @ np.linalg.lstsq(X - X0, an, rcond=None)[0])[:, None].astype(np.float32)
    P[y]["cl"] = cl
def sums(y, truth, n, z, hf, d):   # per valid time: squared error of the forecast (10 leads) and of climatology
    i = np.flatnonzero((Z == z) & (half == hf)); g = G + n * 44; f = lambda x: x[..., i, :][..., g][..., d:] - x[..., i, :][..., g][..., :-d]
    o, c0, fo = f(P[y][truth]), f(P[y]["cl"]), f(P[y]["fc"]); ok = np.isfinite(o) & np.isfinite(c0) & np.isfinite(fo).all(1)
    a = np.where(ok, (o - c0) ** 2, 0).sum((1, 2), dtype=float); b = np.where(ok[:, None], (o[:, None] - fo) ** 2, 0).sum((2, 3), dtype=float); return b, a
R = {(y, k, n, z, hf, d): sums(y, k, n, z, hf, d) for y in P for k in ("ob", "era") for n in range(3) for z in range(3) for hf in (0, 1) for d in DS}
sh = {k: 1 - b.sum(0) / a.sum() for k, (b, a) in R.items()}; rng = np.random.default_rng(1); res = {}
for k in ("ob", "era"):
    kept = tot = sure = thin_ok = thin_n = 0; bad = []
    for n in range(3):
        for z in range(3):
            for hf in (0, 1):
                T_ = []
                for l in range(10):
                    j = next((j for j in range(len(DS)) if min(sh[2021, k, n, z, hf, d][l] for d in DS[j:]) >= .5), None); T_.append("none" if j is None else f"{DS[j] / 2:g}")
                    if j is None: continue
                    q = (2022, "ob", n, z, 1 - hf, DS[j]); s = sh[q][l]; b, a = R[q]; w = rng.multinomial(len(a), np.ones(len(a)) / len(a), 400); tot += 1; kept += s >= .4; sure += np.quantile(1 - (w @ b[:, l]) / (w @ a), .025) >= .4
                    if s < .4: bad.append(f"{V[n]} {ZN[z]} day {l + 1} {DS[j] / 2:g} km: {s:.2f}")
                    if j: thin_n += 1; thin_ok += sh[2022, "ob", n, z, 1 - hf, DS[j - 1]][l] >= .5
                print(f"table from {'balloons' if k == 'ob' else 'ERA5'} | {V[n]} {ZN[z]:8s} half {hf}: " + " ".join(f"{x:>4s}" for x in T_))
    print(f"== chosen on {'balloons' if k == 'ob' else 'ERA5'}: kept {kept}/{tot} = {kept / tot:.0%}, lower bound >= .40 {sure}; one step thinner would reach .50: {thin_ok}/{thin_n}; broken: {bad[:12]}", flush=True); res[k] = kept / tot
print("RULE", "MET" if res["ob"] >= .9 and res["era"] < res["ob"] else "MISSED")

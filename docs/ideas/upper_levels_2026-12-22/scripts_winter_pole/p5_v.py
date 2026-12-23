"""T4 (ideas 17, 18): a day's v (and u) at the winter pole from the last balance wind and from the wave phase, against what is served.
Written before the run. Served mean emulated with a perfect 34 km knot: u = half F1a mean + half MLS layer, v = layer; planned v = 1/4 F1a + 3/4 layer. All arms get a left-out linear corrector on own column + season on top (so the gain is information, not bias);
raw served and planned are shown too. Extra inputs: bw_10/20/30 = balance wind of the pass 10/20/30 days ago at the site (value, quarter-wave-turned value, zonal mean; 11 heights; minus today's net mean);
 turn_L = waves 1-3 of ERA5 T, u, v at 10 hPa, L days old, at the site; site_L = ERA5 wind at the site.
Truth: MLS balance wind (same instrument family as bw_L but another day; ERA5 arms independent) and MERRA-2 wind.
PASS: >= 5 % better at 36-70 km than the corrected served mean on balance wind, winter interval below 0, and better on MERRA-2 too. KILL: < 2 %. Usage: p5_v.py WP
First run (p5_v_void.log) was void: the net mean was taken as MERRA-2 minus error and is empty where MERRA-2 ends below 76 km; now computed from the net itself. Rule unchanged."""
from p3_ceiling import *
from common import ZO, uf, predict
import w1_wind as W1
CO = load(["mu_u"]); R = []
def raw(y):
    with np.load(f"{WP}/wp_{y}.npz") as z: return {k: z[k] for k in ("X", "lat", "lon", "month", "doy", "hour", "year")}
SV = {"u": [], "v": []}; NT = []
for y in range(2006, 2024):
    if not os.path.exists(f"{WP}/f_{y}.npz"): continue
    d = raw(y); mm = d["X"][:, 1:3][:, :, uf.OUT_K]
    for c, i in (("u", 1), ("v", 2)):
        Lm, _ = W1.layer(d, c, d["X"][:, i, uf.K34].astype(float)); SV[c].append(Lm.astype("f4")); 
    R.append(mm); NT.append(np.concatenate([predict({k: v[i:i + 1500] for k, v in d.items()})[1][:, 1:3] for i in range(0, len(mm), 1500)]).astype("f4"))
MR = np.concatenate(R); NT = np.concatenate(NT); SV = {c: np.concatenate(v) for c, v in SV.items()}; X0 = np.c_[M["own"], M["sea"]]
# past balance wind at the site
BW = [dict(np.load(f"data/kit/v3/d8/balance_wind_{k}_v2.npz", allow_pickle=False)) for k in ("fit", "dev")]; BW = {k: np.concatenate([b[k] for b in BW]) if k != "lat" else BW[0][k] for k in ("day", "lat", "uc", "vc", "z_km")}
bd = np.array([(np.datetime64(f"{a // 1000}-01-01") - np.datetime64("1970-01-01")).astype(int) + a % 1000 - 1 for a in BW["day"]]); assert BW["day"].max() < 2024000
zg = uf.geometric(ZO)[C3]; x = np.deg2rad(M["lon"].astype(float)); o = np.zeros_like(x); o1 = o + 1
Bs = [np.stack([o1, np.cos(x), np.sin(x), np.cos(2 * x), np.sin(2 * x)], 1), np.stack([o, -np.sin(x), np.cos(x), -np.sin(2 * x), np.cos(2 * x)], 1), np.stack([o1, o, o, o, o], 1)]
jb = np.argmin(abs(BW["lat"][:, None] - M["lat"][None]), 0); BV = {}
for k in range(len(bd)):     # to the 11 heights once: (day, 34 lat, 11, 5) per component
    for c in "uv":
        a = np.full((34, 11, 5), np.nan, np.float32)
        for j in np.unique(jb):
            z = BW["z_km"][k, :, j] * 1e3; F = BW[c + "c"][k, :, j]; g = np.isfinite(z) & np.isfinite(F).all(1)
            if g.sum() > 5: a[j] = np.stack([np.interp(zg, z[g], F[g, m]) for m in range(5)], 1)
        BV.setdefault(c, []).append(a)
BV = {c: np.stack(v) for c, v in BV.items()}
def past(L):
    t = M["day"].astype(int) - L; i = np.clip(np.searchsorted(bd, t), 1, len(bd) - 1); i = np.where(abs(bd[i] - t) <= abs(bd[i - 1] - t), i, i - 1); bad = abs(bd[i] - t) > 3
    F = np.concatenate([np.einsum("nkc,nc->nk", BV[c][i, jb], b) for c in "uv" for b in Bs], 1); F[bad] = np.nan; return F
for c, i in (("u", 1), ("v", 2)):
    net = NT[:, i - 1]                                  # F1a mean
    sv = .5 * net + .5 * SV[c] if c == "u" else SV[c]; pl = sv if c == "u" else .25 * net + .75 * SV[c]
    for tn, Yt in (("balance wind", M["e" + c] + net), ("MERRA-2", MR[:, i - 1])):
        Y = Yt - pl; col = np.isfinite(Y[M["kind"] == 0]).mean(0) > .5; ok = (M["kind"] == 0) & np.isfinite(np.where(col, Y, 0)).all(1); q = ok & pole; Yn = np.where(col, Y, np.nan); Y = np.where(col, Y, 0); H = np.c_[X0, pl[:, C3], net[:, C3]]
        def arm(nm, F, H=H):
            k = ok & np.isfinite(F).all(1); pb, _ = fitpred(H, Y, k); p, l = fitpred(np.c_[H, F], Y, k); line(nm, Yn, p, pb, k & pole, l)
        P0, l0 = fitpred(H, Y, ok); print(f"\n{c} on {tn}: rows {(q & ~dev).sum()} winters {len(np.unique(win[q & ~dev]))}; rms of the served mean by band " + " ".join("%.1f" % np.sqrt(np.nanmean((Yn + pl - sv)[q & ~dev][:, K] ** 2)) for K in B) + " (CRPS % against the corrected mean)")
        line("served, raw", Yn, sv - pl, P0, q, 0); line("planned, raw", Yn, 0 * pl, P0, q, 0)
        for L in (10, 20, 30): arm(f"balance wind {L} d old", past(L))
        for L in (0, 5, 10): arm(f"wave phase 10 hPa, {L} d", load([f"e10_{L}"])[f"e10_{L}"])
        for L in (5, 10): arm(f"ERA5 at site {L} d + phase", np.c_[load([f"site_{L}"])[f"site_{L}"], load([f"e10_{L}"])[f"e10_{L}"]])
        arm("ERA5 5 d + balance 10 d", np.c_[load(["site_5"])["site_5"], load(["e10_5"])["e10_5"], past(10)])

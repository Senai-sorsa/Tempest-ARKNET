"""Live mode: correct F1a (true column, s1.177 curve) above 34 km with MLS passes of the same UTC day that are at least LAG hours old. Truth SABER (another instrument).
Usage: m2_sameday.py <dir of m1 files> <lag h>
MLS departures = MLS - F1a minus their own mean by 10 deg latitude x season (fit years), smoothed by a Gaussian kernel (latitude, longitude, age); then one factor per level x |lat| group x season half
(ridge regression SABER departure on the smoothed MLS departure, 2016-21) and the sd scaled by the share of variance left. Kernel sizes chosen on 2016-19 -> 2020-21. 2022-23 look only.
RULE (before the run): PASS if T CRPS 50-70 km falls by >= 5 % on SABER 2022-23, day CI below 0, and no band is worse. Control: the MLS map of the file day before (about 10 days old), same method, should gain less."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
import warnings; warnings.simplefilter("ignore")
DR, LAG = sys.argv[1], float(sys.argv[2]); cf = np.load(os.path.join(HERE, "..", "scripts_wind_referee", "curve_fit.npz")); CR, SK = cf["curve"], cf["sdk"]
seas = lambda doy: (np.asarray(doy) // 91.4).astype(int).clip(0, 3); lb = lambda la: np.clip((np.asarray(la) + 90) // 10, 0, 17).astype(int)
M = [np.load(os.path.join(DR, f"mls_{y}.npz")) for y in range(2016, 2024)]; M = {k: np.concatenate([m[k] for m in M]) for k in M[0].files}; fitM = M["day"] < 18993            # 2022-01-01
c = lb(M["lat"]) * 4 + seas(M["doy"]); r = np.nan_to_num(M["r"].astype("f4")); ok = np.isfinite(M["r"]); 
def table(c, r, ok, f, n): return np.stack([np.bincount(c[f], r[f, z] * ok[f, z], n) / np.maximum(np.bincount(c[f], ok[f, z] * 1., n), 1) for z in range(21)], 1)
r = np.where(ok, r - table(c, r, ok, fitM, 72)[c], 0).astype("f4"); days = np.unique(M["day"]); at = {int(d): np.flatnonzero(M["day"] == d) for d in days}
S = load("saber", 2016, 2023); _, mu, sd = predict(S); y = np.where((S["y"] > 150) & (S["y"] < 330), S["y"], np.nan); m0 = mu[:, 0] + CR; s0 = sd[:, 0] * SK; d0 = y - m0
t = (S["lst"] - S["lon"] / 15) % 24; day = S["day"].astype(int); yr = S["year"].astype(int); la, lo = S["lat"].astype(float), S["lon"].astype(float); print("targets", len(t), "with UTC >= 9 h", (t >= 9).mean().round(2))
def smooth(L, W, A, prev=False):
    out = np.full((len(t), 21), np.nan, "f4"); nn = np.zeros(len(t))
    for d in np.unique(day):
        i = np.flatnonzero(day == d)
        if prev:
            q = days[(days < d) & (days >= d - 12)]
            if not len(q): continue
            j, age0 = at[int(q[-1])], 24. * (d - q[-1])
        else:
            if int(d) not in at: continue
            j, age0 = at[int(d)], 0.
        age = t[i][:, None] - M["t"][j][None]; dl = (lo[i][:, None] - M["lon"][j][None] + 180) % 360 - 180; dp = la[i][:, None] - M["lat"][j][None]
        x = dl * np.cos(np.radians(la[i]))[:, None]; g = (np.ones_like(age, bool) if prev else age >= LAG); a = np.zeros_like(age) if prev else (age - LAG)
        w = np.where(g & (abs(dp) < 3 * L) & (abs(x) < 3 * W), np.exp(-.5 * (dp / L) ** 2 - .5 * (x / W) ** 2 - a / A), 0).astype("f4"); s = w.sum(1); nn[i] = s
        den = w @ ok[j].astype("f4"); out[i] = np.where(den > .5, (w @ r[j]) / (den + 1.), np.nan)         # + 1: few passes near -> small correction
    return out, nn
grp = np.digitize(abs(la), [25, 50]) * 2 + np.isin((S["month"].astype(int) + 6 * (la < 0)) % 12, [10, 11, 0, 1, 2, 3])
g0 = lb(la) * 4 + seas(S["doy"]); sok = np.isfinite(d0); f0 = yr < 2022; dev = np.nan_to_num(d0)
def fit(h, f):
    """departures of SABER from its own fixed pattern regressed on h; the fixed pattern itself is not added to the forecast"""
    e = d0 - table(g0, dev, sok, f, 72)[g0]; K = np.zeros((6, 21)); Q = np.ones((6, 21))
    for q in range(6):
        for z in range(21):
            k = f & (grp == q) & np.isfinite(h[:, z] + e[:, z]); a, b = h[k, z].astype(float), e[k, z]
            if k.sum() > 100: K[q, z] = (a * b).sum() / ((a * a).sum() * 1.02); Q[q, z] = np.sqrt(np.mean((d0[k, z] - K[q, z] * a) ** 2) / np.mean(d0[k, z] ** 2))
    return K, Q
def score(h, K, Q, k): c = np.isfinite(h); return crps_g(y[k], (m0 + np.where(c, K[grp] * np.nan_to_num(h), 0))[k], (s0 * np.where(c, Q[grp], 1))[k]), crps_g(y[k], m0[k], s0[k])
B7 = BANDS + [(50, 70)]; late = t >= 9
def show(nm, a, b, k): print(f"  {nm:26s} n {len(a):5d}", " | ".join("{}-{} {:+.1f} [{:+.1f},{:+.1f}]".format(*h, *boot_ratio(np.nanmean(a[:, bi(*h)], 1), np.nanmean(b[:, bi(*h)], 1), day[k])) for h in B7), flush=True)
best = None
for L, W, A in ((4, 12, 12), (4, 20, 12), (7, 12, 12), (7, 20, 12), (4, 20, 1e3)):
    h, nn = smooth(L, W, A); K, Q = fit(h, yr < 2020); k = (yr >= 2020) & f0 & late; a, b = score(h, K, Q, k); v = np.nanmean(a[:, bi(50, 70)]) / np.nanmean(b[:, bi(50, 70)]) - 1; print("choose", L, W, A, f"{v * 100:+.2f} %", flush=True)
    if best is None or v < best[0]: best = (v, L, W, A, h)
_, L, W, A, h = best; K, Q = fit(h, f0); print("chosen", L, W, A, "| lag", LAG, "h | share of late targets corrected", np.isfinite(h[late, 10]).mean().round(2)); print("factor 36-76 step 8, groups |lat| 0-25/25-50/50-90 x other,winter\n", K[:, ::4].round(2))
D = yr >= 2022; print("2022-23, change of T CRPS, %")
for nm, k in [("all, UTC >= 9 h", D & late)] + [(f"|lat| {n}", D & late & (grp // 2 == i)) for i, n in enumerate(("0-25", "25-50", "50-90"))] + [("50-90 winter", D & late & (grp == 5))]: show(nm, *score(h, K, Q, k), k)
hp, _ = smooth(L, W, A, True); Kp, Qp = fit(hp, f0); show("control, map ~10 days old", *score(hp, Kp, Qp, D & late), D & late)

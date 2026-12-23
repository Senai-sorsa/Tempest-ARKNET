"""Tropical warm drift of T (gap_and_faults.md 3.2), checked with separate code and against a fair rival: one fixed shift.
Truth: 00/12 UTC balloons 2022 at the shared places (launch within 1 h, |station - grid ground| <= 150 m, no held-out station, asserted), |lat| < 23.5. Exact Gaussian CRPS per height, served spread.
Arms: S served (net + rep_bias) | F S minus a fixed shift per height x lead, fitted on 2021 balloons in the tropics | R S minus the mean error of the net against ERA5 over the last 180 days,
all tropical places, only valid times at least 5 days before the run start | RF R plus a fixed offset fitted on 2021 balloons after the rolling shift.
RULE (before the run): the rolling shift is confirmed if R/S <= -3 % with the interval below 0 on days 4-10 at both 1-5 and 5-12 km; rolling is needed (not just a refit) only if RF/F <= -1 % with the interval below 0.
Interval: whole valid times resampled. Limit: 2022 was already seen by the report; the code is new, the year is not."""
import os
src = open(os.path.join(os.path.dirname(__file__), "verify_places_balloons.py"), encoding="utf-8").read().split("\nD = {}")[0]
exec(src)
from scipy.stats import norm
TT = np.arange(88, 132); P = {}
for y in (2021, 2022):
    c = F.load(y); v = c["valid"].astype("datetime64[h]"); assert (v.astype("datetime64[Y]").astype(int) + 1970 == y).all(); tr = np.flatnonzero(np.abs(c["lat"]) < 23.5)
    ob = balloons(v, c["oro"])[:, tr][..., TT]; era = c["obs"][:, tr][..., TT]; ob[np.abs(ob - era) > 20] = np.nan
    e = (c["err"][:, :, tr][..., TT] + c["mu"][:, :, tr][..., TT]).astype(float)   # net minus ERA5
    s = np.sqrt(c["sd"][:, :, tr][..., TT] ** 2 + t["rep_sd"][TT] ** 2)
    P[y] = dict(v=v, e=e, s=s, d=e + era[:, None] + t["rep_bias"][TT] - ob[:, None]); print(y, "valid times", len(v), "tropical places", len(tr), "soundings", int(np.isfinite(ob).any(-1).sum()), flush=True)
va = np.concatenate([P[2021]["v"], P[2022]["v"]]); em = np.concatenate([np.nanmean(P[y]["e"], 2) for y in (2021, 2022)])   # valid x lead x height
def roll(v):
    o = np.zeros((len(v), 10, 44))
    for i, w in enumerate(v):
        for l in range(10):
            last = w - np.timedelta64(24 * (l + 1) + 120, "h"); q = (va <= last) & (va > last - np.timedelta64(180 * 24, "h"))
            o[i, l] = np.nanmean(em[q, l], 0) if q.sum() >= 5 else np.nan
    return o
r1, r2 = roll(P[2021]["v"]), roll(P[2022]["v"]); assert np.isfinite(r2).any(-1).all()
f0 = np.nanmean(P[2021]["d"], (0, 2)); g = np.isfinite(r1).any((1, 2)); f1 = np.nanmean((P[2021]["d"] - r1[:, :, None])[g], (0, 2)); print("2021 valid times with a rolling shift", int(g.sum()))
def crps(d, s): z = d / s; return s * (z * (2 * norm.cdf(z) - 1) + 2 * norm.pdf(z) - 1 / np.sqrt(np.pi))
d, s = P[2022]["d"], P[2022]["s"]; A = dict(S=d, F=d - f0[None, :, None], R=d - r2[:, :, None], RF=d - r2[:, :, None] - f1[None, :, None]); C = {k: crps(x, s) for k, x in A.items()}
for bn, lo, hi in (("0-1 km", 0, 999), ("1-5 km", 1000, 4999), ("5-12 km", 5000, 12000), ("12-18 km", 12001, 18000)):
    h = np.flatnonzero((H >= lo) & (H <= hi))
    for tx, ls in (("d1-3", range(3)), ("d4-6", range(3, 6)), ("d7-10", range(6, 10)), ("d4-10", range(3, 10))):
        ix = np.ix_(range(len(d)), ls, range(d.shape[2]), h); ok = np.isfinite(sum(C[k][ix] for k in C)); w = lambda k: np.where(ok, C[k][ix], 0).sum((1, 2, 3))[:, None]
        r = lambda a, b: "{:+.1f} [{:+.1f},{:+.1f}]".format(*(100 * (np.array(F.boot(w(a), w(b))) - 1))); m = lambda k: np.nanmean(np.where(ok, A[k][ix], np.nan))
        print(f"{bn:9s}{tx:6s} mean error K S {m('S'):+.2f} F {m('F'):+.2f} R {m('R'):+.2f} RF {m('RF'):+.2f} | F/S {r('F', 'S')} R/S {r('R', 'S')} RF/S {r('RF', 'S')} | R/F {r('R', 'F')} RF/F {r('RF', 'F')}", flush=True)

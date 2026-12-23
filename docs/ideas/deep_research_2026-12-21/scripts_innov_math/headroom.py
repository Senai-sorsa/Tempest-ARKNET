"""How much forecastable signal is left in the generator's errors? Variance components by pair products (Haseman-Elston regression), no predictor is fitted.
r = (truth - member mean) / member sd, per case and height. Two cases that share an input value must have correlated r if any function of that input is still missing from the
mean, whatever its form: share = E[r_i r_j | pair type] / E[r^2]. The same for the spread with q = log|r| (centred). CRPS left to win ~ share / 2 (mean) for small shares.
Pair types: STN same station, > 45 days apart. SEA same station, day of year within 30, other year (adds the station's season). XYR same station, one case in the fit years
(b5 <= 2021) and one in DEV: a station signal that lasts. DAY other station, same zone (|lat| < 25, 25-55, > 55, by hemisphere), within 2 days, > 3000 km apart: top bound for any
daily hemisphere-wide index. MON the same but 10-30 days apart: bound for slow drivers. ANY other station and zone, > 60 days (control, ~0 apart from the global mean error).
RULE set first: the mean of a cell can still give a jump only if some share is >= 4 % (2 % CRPS) with its station-bootstrap CI above 2 %. All below = no mean-side jump exists with present inputs.
Toy check first: planted shares 0.05 (station) and 0.03 (day) must come back within 0.015.
DEV 2022-23 read only as a diagnostic; b5 is inside the fine-tune years, so its shares are too low for unseen years."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_verify_post_stack"))
from common import *
BD = RE.BAND; rng = np.random.default_rng(0)
def meta(c):
    t = pd.to_datetime(c.time_utc); a, o = np.radians(c.lat.to_numpy(float)), np.radians(c.lon.to_numpy(float))
    xyz = np.stack([np.cos(a) * np.cos(o), np.cos(a) * np.sin(o), np.sin(a)], 1); la = c.lat.to_numpy(float)
    z = np.where(np.abs(la) < 25, 0, np.where(np.abs(la) < 55, 1, 2) * np.sign(la)).astype(int)
    d = ((t - t.min().normalize()).dt.total_seconds() / 86400).to_numpy()
    return dict(st=c.station.to_numpy(str), d=d, y=t.dt.dayofyear.to_numpy(), yr=t.dt.year.to_numpy(), x=xyz, z=z)
def kinds(a, b, cross=False):
    same = a["st"][:, None] == b["st"][None]
    if cross: return {"XYR": same}
    dt = np.abs(a["d"][:, None] - b["d"][None]); dy = np.abs(a["y"][:, None] - b["y"][None]); dy = np.minimum(dy, 365 - dy)
    far = a["x"] @ b["x"].T < np.cos(3000 / 6371); z = a["z"][:, None] == b["z"][None]; oy = a["yr"][:, None] != b["yr"][None]
    return {"STN": same & (dt > 45), "SEA": same & (dy <= 30) & oy, "DAY": ~same & z & far & (dt <= 2), "MON": ~same & z & far & (dt >= 10) & (dt <= 30), "ANY": ~same & ~z & (dt > 60)}
def share(r, s, K, sa, sb, nb=400):
    """r (n, L), s (m, L) with NaN; standardised per height, pooled over the band; bootstrap over stations (pair weight = product of the two draws)."""
    a, b = (np.nan_to_num(q / np.sqrt(np.nanmean(q ** 2, 0))) for q in (r, s)); P = (a @ b.T) * K; N = (np.isfinite(r).astype(float) @ np.isfinite(s).T.astype(float)) * K
    u = np.unique(np.r_[sa, sb]); ia, ib = np.searchsorted(u, sa), np.searchsorted(u, sb); A = np.zeros((len(u), len(u))); C = A.copy()
    np.add.at(A, (ia[:, None], ib[None]), P); np.add.at(C, (ia[:, None], ib[None]), N)
    w = rng.multinomial(len(u), np.ones(len(u)) / len(u), nb).astype(float); diag = bool((K & (sa[:, None] == sb[None])).any())
    f = (lambda M: w @ np.diag(M)) if diag else (lambda M: np.einsum("bi,ij,bj->b", w, M, w))
    e = f(A) / f(C); return 100 * A.sum() / C.sum(), *(100 * np.nanpercentile(e, [2.5, 97.5])), int(K.sum())
def lograt(r): q = np.log(np.abs(r) + .05); return q - np.nanmean(q, 0)
if __name__ == "__main__":
    D = {}
    for n, a in dict(dev=("dev_cases.csv", "dev_truth.npz", "lr4nf4k_msw3a_lqm70s50_sshigh_uv.npz", 2023), b5=("b5_cases.csv", "b5_truth.npz", "b5_lr4nf4k_msw3a.npz", 2021)).items():
        c, Y, X = load(*a); D[n] = (meta(c), {v: (Y[v] - X[v].mean(1)) / X[v].std(1, ddof=1) for v in RE.V}); print(n, len(c), "cases", c.station.nunique(), "stations", c.year.min(), c.year.max())
    Md = D["dev"][0]; Kd = kinds(Md, Md); Mb = D["b5"][0]; Kx = kinds(Mb, Md, True); n = len(Md["st"])
    print("stations in both sets:", len(set(Mb["st"]) & set(Md["st"])))
    _, si = np.unique(Md["st"], return_inverse=True); e = np.sqrt(.05) * rng.normal(size=(99, 6))[si] + np.sqrt(.92) * rng.normal(size=(n, 6))
    wk = Md["d"].astype(int); e += np.sqrt(.03) * rng.normal(size=(wk.max() + 5, 5, 6))[wk // 3, Md["z"] + 2]
    for k in ("STN", "DAY", "ANY"): print("toy", k, "%.1f [%.1f,%.1f] n=%d" % share(e, e, Kd[k], Md["st"], Md["st"]), "| planted: STN 5, DAY 1-3 (3-day bins, pairs within 2 days), ANY 0")
    for lab, tr in (("MEAN", lambda r: r), ("SPREAD", lograt)):
        print(f"\n{lab}: % of the error variance shared by pairs [95 % CI]")
        for v in RE.V:
            for b, j in BD.items():
                r, s = tr(D["dev"][1][v][:, j]), tr(D["b5"][1][v][:, j]); o = {k: share(r, r, K, Md["st"], Md["st"]) for k, K in Kd.items()}; o["XYR"] = share(s, r, Kx["XYR"], Mb["st"], Md["st"])
                print(f"{v} {b:9s}", "  ".join(f"{k} {q[0]:+5.1f} [{q[1]:+5.1f},{q[2]:+5.1f}]" for k, q in o.items()), flush=True)
    print("pairs:", {k: int(K.sum()) for k, K in Kd.items()}, "XYR", int(Kx["XYR"].sum()))

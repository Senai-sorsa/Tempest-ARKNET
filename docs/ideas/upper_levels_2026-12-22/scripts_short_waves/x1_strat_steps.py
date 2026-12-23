"""Are single members at 18-34 km too smooth? Rule set before: "too smooth" = root-mean-square 1 km (or 2 km) step below .90 of the balloons' at the same places.
The 18-34 km sampler (strat_v2_fit2021) is started from each fine balloon's OWN 16, 17, 18 km values; its draw is compared with the same balloon higher up.
2017-2018 are fit years of the sampler, so this only judges SIZES of steps, not skill. Second source: fit rows from IGRA themselves (by era).
Usage: x1_strat_steps.py <bal_t dir>  (cwd = repo root)"""
import sys, glob, os, numpy as np, pandas as pd
sys.path.insert(0, os.getcwd())
from tempest.output import strat_ext as se
from tempest.ingest import indices
tab = indices.load("data/raw/indices"); tab.index = pd.to_datetime(tab.index.astype(str)) if not isinstance(tab.index, (pd.DatetimeIndex, pd.PeriodIndex)) else tab.index
key = {(i.year, i.month): (r.qbo30, r.qbo50) for i, r in tab.iterrows()}
ext = se.StratExt("models/global/strat_v2_fit2021")
LINKS = os.environ.get("LINKS")  # LINKS=1: the learned links of strat_links.py
if LINKS: sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import strat_links as SL; BL = SL.load()
hz = np.array([16, 17, 18, *(se.EXT_M / 1000)]); ZL = hz[2:14]   # 18..30 km by 1 km
def run(Y, lat, lon, elev, when, nm):  # Y (n, 3 u v T, len(hz))
    q = np.array([key.get((w.year, w.month), (np.nan,) * 2) for w in pd.DatetimeIndex(when)], float)
    ok = np.isfinite(Y[:, :, :3]).all((1, 2)) & np.isfinite(q).all(1); Y, lat, lon, elev, when, q = Y[ok], lat[ok], lon[ok], elev[ok], when[ok], q[ok]
    o = (ext.sample if not LINKS else lambda *p, **k: SL.sample(ext, BL, *p, **k))(lat, lon, when, elev, {v: Y[:, i, :3] for i, v in enumerate("uvT")}, q, seed=1)
    M = np.stack([np.concatenate([Y[:, i, 2:3], o[v]], 1) for i, v in enumerate("uvT")], 1); R = Y[:, :, 2:]
    M = np.where(np.isfinite(R), M, np.nan)
    print(f"== {nm}: n {len(Y)}, to 30 km {np.isfinite(R[:, 0, 12]).sum()}")
    for a, b in ((0, 25), (25, 50), (50, 91)):
        m = (abs(lat) >= a) & (abs(lat) < b)
        if m.sum() < 60: continue
        for i, v in enumerate("uvT"):
            f = lambda x, L: np.sqrt(np.nanmean((x[m][:, i, L:13] - x[m][:, i, :13 - L]) ** 2, 0))
            c = lambda x: np.sqrt(np.nanmean(np.diff(x[m][:, i, :13], 2, axis=1) ** 2, 0))
            A = lambda r: f"{r[:4].mean():.2f} {r[4:8].mean():.2f} {r[8:].mean():.2f}"
            p = lambda x: np.nanquantile(abs(np.diff(x[m][:, i, :13], axis=1)), [.5, .9, .99, .999])
            print(f"{a}-{b} {v} member/balloon rms step (18-22|22-26|26-30 km) 1 km {A(f(M,1)/f(R,1))} | 2 km {A(f(M,2)/f(R,2))} | 5 km {(f(M,5)/f(R,5)).mean():.2f} | bend {A(c(M)/c(R))} | seen 1 km {f(R,1).mean():.2f} | size at 50/90/99/99.9 % {(p(M)/p(R)).round(2)}")
if __name__ == "__main__":
    B = [dict(np.load(f, allow_pickle=True)) for f in sorted(glob.glob(sys.argv[1] + "/*.npz"))]
    print({k: (v.shape, v[:2] if v.ndim == 1 else "") for k, v in B[0].items()})
    X = np.concatenate([b["X"] for b in B]); j = ((hz - 16) * 100).round().astype(int); lat = np.concatenate([b["lat"] for b in B]).astype(float)
    when = np.array([f"{int(y)}-{int(m):02d}-15T12:00" for b in B for y, m in zip(b["year"], b["month"])], "datetime64[m]")
    run(X[:, :, j].astype(float), lat, np.zeros(len(lat)), np.zeros(len(lat)), when, "fine balloons (longitude, height of ground and hour set to 0/0/12)")
    d = np.load("data/train/strat_rows.npz"); H = d["heights"] if "heights" in d.files else np.arange(16000, 40001, 1000); print(d.files, H[:4])
    t = d["time"]; yr = t.astype("datetime64[Y]").astype(int) + 1970; rng = np.random.default_rng(0)
    for y0, y1 in ((1995, 2000), (2005, 2010), (2017, 2019)):
        k = np.sort(rng.choice(np.flatnonzero((yr >= y0) & (yr < y1)), 40000, replace=False)); hj = [int(np.argmin(abs(H - h * 1000))) for h in hz]
        Y = np.stack([d[v][k][:, hj].astype(float) for v in "uvT"], 1); Y[Y < -9000] = np.nan; Y /= 10
        g = lambda n: d[n][k].astype(float)
        run(Y, g("lat"), g("lon"), g("elev"), t[k].astype("datetime64[m]"), f"IGRA rows {y0}-{y1-1}")

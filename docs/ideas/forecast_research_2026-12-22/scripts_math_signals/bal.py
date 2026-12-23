"""Balloons at the sample's places and times (same rules as scripts_gap/g6s_balloons.py), cached in $FC/../sig. No held-out station (asserted)."""
from gapv import *
from tempest.geo import global_store as gs
from tempest.ingest.igra_to_heights import load as igra
H = np.asarray(HEIGHTS, float); MAXD = dict(u=40, v=40, T=20, RH=200); CD = os.environ["FC"].rstrip("/") + "/../sig"
LEADS = {"d1": [0], "d2-3": [1, 2], "d4-6": [3, 4, 5], "d7-10": [6, 7, 8, 9]}


def balloons(S, yr, var):
    assert yr in (2021, 2022); os.makedirs(CD, exist_ok=True); fn = f"{CD}/bal_{yr}_{var}.npy"
    if os.path.exists(fn): return np.load(fn)
    d = np.load(gs.HRES + "/points.npz"); st = d["igra"][S["point"]]; assert not set(d["held_igra"].tolist()) & set(st.tolist())
    o = np.full((len(S["valid"]), 400, 44), np.nan, np.float32)
    for p, s in enumerate(st):
        f = f"data/igra_heights/{s}.npz"
        if not os.path.exists(f): continue
        q = igra(f); tm = np.asarray(q["time"]).astype("datetime64[h]"); y = np.flatnonzero(tm.astype("datetime64[Y]").astype(int) + 1970 == yr)
        if not len(y): continue
        for i, w in enumerate(S["valid"]):
            dt = np.abs((tm[y] - w).astype(int)); k = y[np.argmin(dt)]
            if dt.min() > 1: continue
            dz = float(q["elev"][k]) - float(S["oro"][p])
            if not abs(dz) <= 150: continue
            x = np.asarray(q[var][k, :44], float); ok = np.isfinite(x)
            if ok.sum() < 5: continue
            z = np.interp(H - dz, H[ok], x[ok], left=np.nan, right=np.nan)
            z[[np.abs(H[ok] - h).min() > max(300, .1 * h) for h in H - dz]] = np.nan
            if dz > 0: z[H < dz + 10] = np.nan
            o[i, p] = z
    o[np.abs(o - S["obs"]) > MAXD[var]] = np.nan
    np.save(fn, o); return o

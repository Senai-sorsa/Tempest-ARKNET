"""Features and errors for the ceiling study, one file per year (scratch). No fitting here except the fixed F1a net. Usage: p2_feat.py WP WW y0 y1
WP = folder of p1_rows output, WW = folder of the ERA5 5-day cache (scripts_wild_waves/w1_cache.py: 00 UTC, 18 levels 100..~0.01 hPa, 6 deg lat, 10 deg lon).
Errors: eT = satellite T - F1a mean; eu, ev = MLS balance wind at the site - F1a mean (MLS rows only); mu/mv = MERRA-2 wind - F1a mean (second truth).
Heights of the 11 predictor levels: 36, 40, ... 76 km geopotential. Lags in days; the ERA5 cache is 5-daily, the satellite files about 10-daily."""
import sys, os
WP, WW, Y0, Y1 = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); assert Y1 <= 2023
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
from common import ZO, uf, predict, RD, G0, np
K11 = np.arange(0, 21, 2); LAGE = (0, 5, 10, 15, 20, 30); LAGS = (10, 20, 30)
D0 = np.datetime64("1970-01-01")
def e5(y):
    with np.load(f"{WW}/e5_{y}.npz") as z: d = {k: z[k] for k in z.files}
    s = d["date"].astype(str); d["day"] = (np.array([np.datetime64(f"{a[:4]}-{a[4:6]}-{a[6:8]}") for a in s]) - D0).astype(int); return d
BW = [dict(np.load(f"data/kit/v3/d8/balance_wind_{k}_v2.npz", allow_pickle=False)) for k in ("fit", "dev")]
BW = {k: np.concatenate([b[k] for b in BW]) if BW[0][k].shape[:1] == (len(BW[0]["day"]),) else BW[0][k] for k in ("day", "lat", "uc", "vc", "z_km")}
bday = np.array([(np.datetime64(f"{a // 1000}-01-01") - D0).astype(int) + a % 1000 - 1 for a in BW["day"]]); assert BW["day"].max() < 2024000
def base(lo, k): x = np.deg2rad(lo); return np.stack([np.ones_like(x)] + [f(j * x) for j in range(1, k + 1) for f in (np.cos, np.sin)], 1)
def latw(grid, la):
    """grid ascending -> lower index, weight"""
    j = np.clip(np.searchsorted(grid, la) - 1, 0, len(grid) - 2); return j, np.clip((la - grid[j]) / (grid[j + 1] - grid[j]), 0, 1)
def near(days, t, tol):
    """nearest index within tol days, strictly not later than t; -1 if none"""
    q = np.searchsorted(days, t); b = np.full(len(t), -1)
    for i, (a, x) in enumerate(zip(q, t)):
        c = [k for k in (a - 1, a) if 0 <= k < len(days) and abs(days[k] - x) <= tol]
        if c: b[i] = min(c, key=lambda k: abs(days[k] - x))
    return b
def vint(zq, z, x):
    """rows: x (n, lev) on z (n, lev) ascending -> (n, len(zq))"""
    return np.stack([np.interp(zq, a, b) for a, b in zip(z, x)])
for y in range(Y0, Y1 + 1):
    po = f"{WP}/f_{y}.npz"
    if os.path.exists(po): continue
    with np.load(f"{WP}/wp_{y}.npz") as z: d = {k: z[k] for k in z.files}
    n = len(d["day"]); rows = {k: d[k] for k in ("X", "lat", "lon", "month", "doy", "hour", "year")}
    mu = np.empty((n, 3, 21)); sd = np.empty((n, 3, 21))
    for i in range(0, n, 1500):
        _, mu[i:i + 1500], sd[i:i + 1500] = predict({k: v[i:i + 1500] for k, v in rows.items()})
    la, lo, day = d["lat"].astype(float), d["lon"].astype(float), d["day"].astype(int); sg = np.sign(la); o = {}
    o["eT"] = d["T"] - mu[:, 0]; o["mu_u"] = d["X"][:, 1][:, uf.OUT_K] - mu[:, 1]; o["mu_v"] = d["X"][:, 2][:, uf.OUT_K] - mu[:, 2]; o["mT"] = d["X"][:, 0][:, uf.OUT_K] - mu[:, 0]
    # balance wind at the site
    ib = near(bday, day, 0); zg = uf.geometric(ZO); B2 = base(lo, 2)
    for c, i in (("u", 1), ("v", 2)): o["e" + c] = np.full((n, 21), np.nan)
    blat = BW["lat"].astype(float); jb, wb = latw(blat, la)
    for r in np.flatnonzero((ib >= 0) & (d["kind"] == 0)):
        for c, i in (("u", 1), ("v", 2)):
            F = BW[c + "c"][ib[r]]; x = (1 - wb[r]) * F[:, jb[r]] @ B2[r] + wb[r] * F[:, jb[r] + 1] @ B2[r]; zz = BW["z_km"][ib[r], :, jb[r] + int(wb[r] > .5)] * 1e3; ok = np.isfinite(x) & np.isfinite(zz)
            if ok.sum() > 5: o["e" + c][r] = np.interp(zg, zz[ok], x[ok], left=np.nan, right=np.nan) - mu[r, i]
    own = d["X"][:, :3][:, :, uf.IN_K]; o["own"] = own.reshape(n, -1); w = 2 * np.pi * d["doy"] / 365.25
    o["sea"] = np.stack([f(k * w) * g for k in (1, 2) for f in (np.cos, np.sin) for g in (np.ones(n), abs(la) / 60)] + [abs(la) / 60, (la / 60) ** 2, d["hour"] / 12, d["kind"]], 1)
    # ERA5: this and the previous year
    Es = [e5(q) for q in (y - 1, y)]; ed = np.concatenate([e["day"] for e in Es]); EX = np.concatenate([e["X"] for e in Es]); glat = Es[0]["lat"].astype(float); glon = Es[0]["lon"].astype(float)
    ZKM = np.array([15.6, 17.1, 18.2, 20.2, 24.1, 27.5, 32.5, 35, 38.8, 43.3, 48.6, 53.5, 57.1, 61.2, 65.9, 68.4, 71.2, 74.1]); lnp = np.log(101325.0) - ZKM / 7
    asc = np.argsort(glat); gl = glat[asc]; jl, wl = latw(gl, la); x = np.deg2rad(glon); Bg = np.stack([np.ones_like(x)] + [2 * f(j * x) for j in (1, 2, 3) for f in (np.cos, np.sin)]) / len(glon)
    dl = glon[1] - glon[0]; q = (lo % 360) / dl; q0 = np.floor(q).astype(int) % len(glon); q1 = (q0 + 1) % len(glon); wq = (q - np.floor(q))[:, None, None]
    j60 = np.array([int(np.argmin(abs(gl - s * 60))) for s in (1, -1)]); jcap = np.array([int(np.argmin(abs(gl - s * 78))) for s in (1, -1)]); hh = (sg < 0).astype(int)
    lp34 = d["X"][:, 4, uf.K34].astype(float)
    for L in LAGE:
        ii = near(ed, day - L, 2 if L else 0); bad = ii < 0; ii = np.where(bad, 0, ii)
        P = {}
        for nm, kl in (("10", 6), ("1", 10)):
            G = np.zeros((n, 3, 7)); g60 = np.zeros((n, 4))
            for t in np.unique(ii):
                m = np.flatnonzero(ii == t); A = EX[t][:, kl][:, asc].astype(float) @ Bg.T      # (3, lat, 7)
                G[m] = ((1 - wl[m])[:, None, None] * A[:, jl[m]].transpose(1, 0, 2) + wl[m][:, None, None] * A[:, jl[m] + 1].transpose(1, 0, 2))
                g60[m, 0:2] = A[:2, j60[hh[m]], 0].T; g60[m, 2] = A[0, jcap[hh[m]], 0]; g60[m, 3] = np.hypot(A[0, j60[hh[m]], 1], A[0, j60[hh[m]], 2])
            c = [G[:, :, 0]]
            for k in (1, 2, 3):
                C, S = np.cos(k * np.deg2rad(lo))[:, None], np.sin(k * np.deg2rad(lo))[:, None]; c += [G[:, :, 2 * k - 1] * C + G[:, :, 2 * k] * S, G[:, :, 2 * k] * C - G[:, :, 2 * k - 1] * S]
            f = np.concatenate(c + [g60], 1); f[bad] = np.nan; o[f"e{nm}_{L}"] = f
        v = np.zeros((n, 3, 18))
        for t in np.unique(ii):
            m = np.flatnonzero(ii == t); A = EX[t][:, :, asc].astype(float)
            a = lambda j: A[:, :, j, q0[m]].transpose(2, 0, 1) * (1 - wq[m]) + A[:, :, j, q1[m]].transpose(2, 0, 1) * wq[m]
            v[m] = (1 - wl[m])[:, None, None] * a(jl[m]) + wl[m][:, None, None] * a(jl[m] + 1)
        v[:, 0] += 250; T = v[:, 0]; dz = RD / G0 * .5 * (T[:, 1:] + T[:, :-1]) * -np.diff(lnp); z = np.concatenate([np.zeros((n, 1)), np.cumsum(dz, 1)], 1)
        z0 = np.array([np.interp(-a, -lnp, b) for a, b in zip(lp34, z)]); z = z - z0[:, None] + 34e3   # today's pressure at 34 km as anchor
        s = np.stack([vint(ZO, z, v[:, c]) for c in range(3)], 1) - mu; s[bad] = np.nan; o[f"site_{L}"] = s.reshape(n, -1)       # all 21 levels, T u v
        if L == 0: U = {h: EX[:, 1, 6][:, asc][:, j60[h]].astype(float).mean(-1) for h in (0, 1)}
    # days since the last reversal at 60 deg, 10 hPa (winter months only)
    mon = (D0 + ed).astype("datetime64[M]").astype(int) % 12 + 1; ds = np.full(n, 120.0)
    for h, ms in ((0, (11, 12, 1, 2, 3)), (1, (6, 7, 8, 9, 10))):
        ev = ed[(U[h] < 0) & np.isin(mon, ms)]
        for r in np.flatnonzero(hh == h):
            k = ev[ev <= day[r]]; ds[r] = min(120, day[r] - k[-1]) if len(k) else 120
    o["dsince"] = ds; o["clock"] = np.stack([np.clip(1 - abs(ds - c) / w_, 0, 1) for c, w_ in ((0, 10), (10, 10), (20, 10), (30, 10), (45, 15), (60, 20))], 1)
    # satellites: field of the last passes (MLS, SABER), at the site; and the net's own misses
    FK, FF = [], []; W2 = {}
    for q_ in (y - 1, y):
        p = f"{WP}/wp_{q_}.npz"
        if os.path.exists(p):
            with np.load(p) as zz: FK.append(zz["fkey"]); FF.append(zz["field"])
    FK, FF = np.concatenate(FK), np.concatenate(FF); jf, wf = latw(d["flat"].astype(float), la)
    for kind, nm in ((0, "mls"), (1, "sab")):
        m = FK[:, 1] == kind; fd, fF = FK[m, 0], FF[m]
        for L in (0,) + LAGS:
            ii = near(fd, day - L, 3 if L else 0); bad = ii < 0; ii = np.where(bad, 0, ii); a = (1 - wf)[:, None, None] * fF[ii, jf] + wf[:, None, None] * fF[ii, jf + 1]
            s = np.einsum("nkc,nc->nk", a, B2) - mu[:, 0]; zm = a[:, :, 0] - mu[:, 0]; s[bad] = np.nan; zm[bad] = np.nan; o[f"{nm}_{L}"] = np.concatenate([s, zm], 1).astype("f4")
    o.update(lat=la, lon=lo, day=day, kind=d["kind"], doy=d["doy"], year=d["year"], sdT=sd[:, 0], sdu=sd[:, 1], sdv=sd[:, 2])
    np.savez(po, **{k: np.asarray(v, "f4") if np.asarray(v).dtype.kind == "f" else v for k, v in o.items()}); print(y, n, "finite share", {k: round(float(np.isfinite(o[k]).all(1).mean()), 2) for k in ("eT", "eu", "e10_0", "site_5", "site_30", "mls_0", "mls_10", "mls_30", "sab_10")}, "share within 60 d of a reversal N/S", [round(float((ds[hh == h] < 60).mean()), 2) for h in (0, 1)], flush=True)

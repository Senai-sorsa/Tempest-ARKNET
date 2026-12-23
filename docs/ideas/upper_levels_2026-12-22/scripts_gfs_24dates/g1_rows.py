"""s1.173 test, step 1: rows. 24 dates 2019-2021 (12 UTC), GFS leads 24 and 120 h (files end at 1 hPa, about 47 km). Usage: g1_rows.py OUT part nparts
Points: MLS and SABER within 3 h (400 each), balloons within 1 h (all stations in strat_rows). MERRA-2 and MLS balance winds at the MLS points.
chain = GFS 16-18 km -> strat_ext -> F1a (T), served wind (u half F1a half layer, v layer, knot 34 km). gfs34 = GFS 18-34 km straight into F1a and the knot. gfs = raw."""
import sys, os, glob, re, warnings, zipfile, numpy as np, pandas as pd, eccodes as ec
warnings.simplefilter("ignore"); np.seterr(all="ignore")
OUT, PART, NP = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); os.makedirs(OUT, exist_ok=True); HERE = os.path.dirname(os.path.abspath(__file__)); W = f"{HERE}/../scripts_wild_waves"
exec(open(f"{W}/w6_gfs_score.py").read().split("rec = []")[0].split('"""', 2)[2].replace("D = sys.argv[1]; ", "")); M = 16
src = open(f"{W}/w7_gfs_f1a.py").read(); exec("def grib(" + src.split("def grib(")[1].split("\nZE = ")[0])
import f1a_mls_judge as J
TAI = np.datetime64("1993-01-01T00:00:00", "s"); h_ = lambda k: np.timedelta64(k, "h"); GEO = F.geometric(Z)
WL = dict(np.load("models/global/upper_wind_v2/upper_wind.npz")); BW = dict(np.load("data/kit/v3/d8/balance_wind_fit_v2.npz")); assert BW["day"].max() < 2022000
wv = lambda lo: np.stack([np.ones_like(lo), np.cos(lo), np.sin(lo), np.cos(2 * lo), np.sin(2 * lo)], 1)
def layer(c, la, lo, mon, knot):                  # api._upper_wind_clim + knot offset, e-fold 30 km (copied from scripts_upper_34_80/w1_wind.py)
    lc, zg = WL["mls_lat"].astype(float), WL["mls_z_km"] * 1e3; j = np.clip(np.searchsorted(lc, la) - 1, 0, len(lc) - 2); w = np.clip((la - lc[j]) / (lc[j + 1] - lc[j]), 0, 1)[:, None, None]
    C = WL[f"mls_{c}"].astype(float)[mon]; p = np.einsum("nzk,nk->nz", (1 - w) * C[j] + w * C[j + 1], wv(np.deg2rad(lo))); z = GEO[F.OUT_K]
    return np.stack([np.interp(z, zg, r) for r in p]) + (knot - p[:, 0])[:, None] * np.exp(-(z - 34e3) / 30e3)
def balance(vt, la, lo):
    x = pd.Timestamp(vt); q = np.flatnonzero(BW["day"] == x.year * 1000 + x.dayofyear); o = np.full((len(la), 2, 30), np.nan)
    if len(q):
        B_ = wv(np.deg2rad(lo)); j = np.abs(BW["lat"][:, None] - la[None]).argmin(0)
        for r in np.flatnonzero(np.abs(la) >= 15):
            for i, c in enumerate("uv"):
                y, z = BW[c + "c"][q[0], :, j[r]] @ B_[r], BW["z_km"][q[0], :, j[r]] * 1e3; k = np.isfinite(y) & np.isfinite(z)
                if k.sum() > 3: o[r, i] = np.interp(GEO, z[k], y[k], left=np.nan, right=np.nan)
    return o
files = sorted(glob.glob("data/raw/dl_gfs_s1173/gfs_*.grib2")); val = sorted({re.search(r"valid(\d{10})", p)[1] for p in files}); assert max(val) < "2022"
VT = np.array([np.datetime64(f"{v[:4]}-{v[4:6]}-{v[6:8]}T{v[8:]}", "h") for v in val])
bal = f"{OUT}/balloons.npz"
if not os.path.exists(bal):
    assert PART == 0; fn = "data/train/strat_rows.npz"; z = np.load(fn); d = {k: z[k] for k in ("time", "st", "station", "lat", "lon", "elev")}; t = d["time"].astype("datetime64[h]")
    need = np.flatnonzero(np.isin(t, np.concatenate([VT - h_(1), VT, VT + h_(1)]))); X = {}
    for v in ("u", "v", "T"):
        with zipfile.ZipFile(fn).open(v + ".npy") as f:
            np.lib.format.read_magic(f); sh, fo, dt = np.lib.format.read_array_header_1_0(f); assert fo and dt.itemsize == 2; X[v] = np.empty((len(need), sh[1]), "i2")
            for j in range(sh[1]): X[v][:, j] = np.frombuffer(f.read(2 * sh[0]), dt)[need]
    np.savez(bal, heights=z["heights"], test=SE.test_station_mask(d)[d["st"][need]], **{k: d[k][need] for k in ("time", "st", "lat", "lon", "elev")}, **X); print("balloon rows", len(need), flush=True)
SO = dict(np.load(bal)); assert SO["time"].max() < np.datetime64("2022-01-01")
def sonde(vt):
    i = np.flatnonzero(np.abs(SO["time"].astype("datetime64[h]") - vt.astype("datetime64[h]")) <= h_(1)); y = np.full((len(i), 3, 30), np.nan)
    for a, q in enumerate("Tuv"):
        v = np.where(SO[q][i] == SE.MISSING, np.nan, SO[q][i] / 10.)
        for r in range(len(i)):
            y[r, a] = interp(SO["heights"] + SO["elev"][i][r], v[r], 2500.)
    return i, y
def pts(vt):
    x = pd.Timestamp(vt); k = f"{x.year}_{x.dayofyear:03d}"; o = []; r = np.random.default_rng(3); cut = lambda i, n: i if len(i) <= n else np.sort(r.choice(i, n, replace=False))
    if os.path.exists(p := f"data/raw/sat_d8/mls/{k}.npz"):
        z = np.load(p); i = cut(np.flatnonzero((z["gph_status"] % 2 == 0) & (z["gph_quality"] > .7) & (z["status"] % 2 == 0) & (z["convergence"] < 1.03) & np.isfinite(z["lat"]) & (abs(TAI + np.nan_to_num(z["time_tai93"]).astype("timedelta64[s]") - vt) < h_(3))), 400); o.append((z["lat"][i], z["lon"][i], np.zeros(len(i), int), i))
    if os.path.exists(p := f"data/raw/sat_d8/saber/{k}.npz"):
        z = np.load(p); i = cut(np.flatnonzero((z["yyyyddd"] == x.year * 1000 + x.dayofyear) & np.isfinite(z["lat"]) & (abs(vt.astype("datetime64[D]").astype("datetime64[s]") + z["sec"].astype("timedelta64[s]") - vt) < h_(3))), 400); o.append((z["lat"][i], z["lon"][i], np.ones(len(i), int), i))
    return [np.concatenate(q) for q in zip(*o)]
def arms(g, vt):
    n = len(g["lat"]); t = pd.Timestamp(vt); lo = (g["lon"] + 180) % 360 - 180; ok = np.isfinite(g["gh"]) & np.isfinite(g["t"]) & np.isfinite(g["u"]); r = lambda x: np.repeat(np.asarray(x), M, 0); el = np.maximum(g["orog"].astype(float), 0); E = r(el); mon = t.month - 1
    raw = np.stack([np.array([interp(h.astype(float), q.astype(float), 9000.) for h, q in zip(g["gh"], g[a])]) for a in "tuv"], 1); o3 = np.array([F.o3_column(B, a, b, mon, t.hour) for a, b in zip(g["lat"], lo)]); lnp = lambda z: np.array([np.interp(z, h[o], np.log(g["p"][o] * 100)) for h, o in zip(g["gh"], ok)])
    dd = lambda X, k: {"X": X, "lat": np.repeat(g["lat"], k).astype(np.float32), "lon": np.repeat(lo, k).astype(np.float32), "month": np.full(n * k, mon), "doy": np.full(n * k, t.dayofyear - 1, np.float32), "hour": np.full(n * k, float(t.hour))}
    top = {v: r(np.array([np.interp(el[i] + np.array(SE.COND, float), g["gh"][i][ok[i]], g[a][i][ok[i]]) for i in range(n)])) for v, a in zip("Tuv", "tuv")}
    s = SE.sample_ext(EXT, r(g["lat"]), r(g["lon"]), np.full(n * M, vt), E, top, TAB, seed=1); hz = np.r_[np.array(SE.COND, float), EXT_M]; X = np.zeros((n * M, 5, 30), np.float32)
    for q, v in enumerate("Tuv"): X[:, q, F.IN_K] = np.array([np.interp(Z[F.IN_K], hz + e, y) for e, y in zip(E, np.concatenate([top[v], s[v]], 1))])
    Tm = X[:, 0, F.IN_K]; X[:, 4, F.K34] = r(lnp(18000.)) - (G / Rd * 1000. * (1 / Tm[:, 1:] + 1 / Tm[:, :-1])).sum(1); X[:, 3, F.IN_K] = r(o3); _, mu, sd = F.predict(B, dd(X, M))
    al = np.concatenate([X[:, :3, F.IN_K], mu + sd * np.stack([F.corr_eps(n * M, 7 + q) for q in range(3)], 1)], 2).reshape(n, M, 3, 30); cs = al.std(1, ddof=1); cm = al.mean(1); la = np.asarray(g["lat"], float)
    def wind(m): L = {c: layer(c, la, lo, mon, m[:, q, F.K34]) for q, c in ((1, "u"), (2, "v"))}; m = m.copy(); m[:, 1, F.OUT_K] = .5 * m[:, 1, F.OUT_K] + .5 * L["u"]; m[:, 2, F.OUT_K] = L["v"]; return m
    X = np.zeros((n, 5, 30), np.float32); X[:, :3, F.IN_K] = raw[:, :, F.IN_K]; X[:, 3, F.IN_K] = o3; X[:, 4, F.K34] = lnp(34000.); _, mu, sd = F.predict(B, dd(X, 1)); m3 = np.concatenate([raw[:, :, F.IN_K], mu], 2)
    return dict(m_chain=wind(cm), s_chain=cs, m_gfs=raw, m_gfs34=wind(m3), s_gfs34=np.concatenate([np.ones_like(raw[:, :, F.IN_K]), sd], 2), f_chain=cm[:, 1:, F.OUT_K], f_gfs34=m3[:, 1:, F.OUT_K])
if __name__ == "__main__":
    for p in files:
        m = re.search(r"_f(\d+)_valid(\d{8})(\d\d)", p); ld, day, hh = int(m[1]), m[2], m[3]
        if val.index(day + hh) % NP != PART or os.path.exists(c := f"{OUT}/r_{day}_{ld}.npz"): continue
        vt = np.datetime64(f"{day[:4]}-{day[4:6]}-{day[6:]}T{hh}:00:00", "s"); la, lo, kind, idx = pts(vt); si, sy = sonde(vt); y = np.full((len(la), 3, 30), np.nan); y[:, 0] = truth(day, kind, idx)
        LA, LO, K = np.r_[la, SO["lat"][si]].astype(float), np.r_[lo, SO["lon"][si]].astype(float), np.r_[kind, np.full(len(si), 2)]; y = np.concatenate([y, sy]); g = grib(p, LA, LO); g.update(lat=LA, lon=LO); a = arms(g, vt)
        a_, lat, lon = J.D6.read_day(f"data/raw/merra2_d6/{day}.nc4"); import xarray as xr
        with xr.open_dataset(f"data/raw/merra2_d6/{day}.nc4") as ds: k = int(np.flatnonzero(ds["time"].values.astype("datetime64[h]") == vt.astype("datetime64[h]"))[0])
        mer = np.stack([a_[k][:3][:, :, J.nearest(lat, lon, x, (z_ + 180) % 360 - 180)] for x, z_ in zip(LA, LO)]); np.savez(c, y=y, bal=balance(vt, LA, LO), mer=mer, kind=K, lat=LA, lon=LO, mon=np.full(len(LA), vt.astype("datetime64[M]").astype(int) % 12), test=np.r_[np.zeros(len(la), bool), SO["test"][si]], **a); print(day, ld, np.bincount(K, minlength=3), flush=True)

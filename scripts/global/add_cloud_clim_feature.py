"""I4 ladder v3 (MASTER_PLAN I4): the place's climatological cloud / boundary-layer state as generator inputs, so the
moist (saturated) end of RH has a predictor (H5d has no moisture or cloud input). Columns (CC_NAMES): ERA5 total cloud
cover mean and log SD, log boundary-layer height mean, log(1 + CAPE) mean, at the row's place and time (annual x diurnal
harmonics, tempest.geo.clim basis; the extra store samples one hour a day that steps through the diurnal cycle).

    python scripts/global/add_cloud_clim_feature.py fit models/global/cloud_clim_le2020.npz      # years <= 2020 only
    python scripts/global/add_cloud_clim_feature.py overlay SRC.npz DST.npz models/global/cloud_clim_le2020.npz   # [--chain: SRC may be an overlay]

Lookup is the nearest store point (training rows sit on store points; shortcut: a bench station takes its nearest
point's climatology, up to ~1 grid cell away, use a gridded fit if that ever matters). Never overwrites.
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tempest.geo import clim  # noqa: E402

CC_NAMES = ["cc_tcc_mu", "cc_tcc_lsd", "cc_lblh_mu", "cc_lcape_mu"]
LAST = 2020


def _y(m):
    """decoded extra month -> (days, P, 3): tcc (0-1), log blh (m), log(1 + cape)."""
    return np.stack([np.clip(m["tcc"], 0, 1), np.log(np.maximum(m["blh"], 1.0)), np.log1p(np.maximum(m["cape"], 0.0))], -1).astype(np.float32)


def fit(out):
    from tempest.geo import global_store as gs
    if os.path.exists(out):
        raise SystemExit(f"{out} exists: never overwritten")
    pts = gs.points()
    ms = gs.months(1991, LAST, store=gs.EXTRA)
    assert ms and int(ms[-1][:4]) <= LAST
    T, Y = [], []
    for name in ms:
        m = gs.extra(name)
        T.append(np.asarray(m["valid_time"], "datetime64[s]"))
        Y.append(_y(m))
    t, y = np.concatenate(T), np.concatenate(Y)                       # (n, ), (n, P, 3)
    P = len(pts["lat"])
    mu = np.zeros((P, 35, 3), np.float32); lv = np.zeros_like(mu)
    for p in range(P):
        c = clim.fit(t, np.full(len(t), pts["lon"][p]), y[:, p], last_year=LAST)
        mu[p], lv[p] = c["mu"], c["logvar"]
    np.savez(out, mu=mu, logvar=lv, lat=pts["lat"], lon=pts["lon"], last=np.array(LAST), months=np.array([ms[0], ms[-1]]))
    print(f"wrote {out}: {P} points, {len(t):,} days {ms[0]}..{ms[-1]}")


def nearest(tab, lat, lon):
    la, lo = np.radians(tab["lat"]), np.radians(tab["lon"])
    xyz = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], 1)
    a, b = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    q = np.stack([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)], 1)
    out = np.empty(len(q), int)
    for i in range(0, len(q), 4000):   # (4000, P) float64 ~240 MB per chunk
        out[i:i + 4000] = np.argmax(q[i:i + 4000] @ xyz.T, 1)
    return out


def values(tab, lat, lon, times):
    """-> (n, 4) float32 CC_NAMES at the rows' nearest store point and times."""
    if int(tab["last"]) > LAST:
        raise SystemExit("cloud climatology fit past 2020: DEV leak")
    p = nearest(tab, lat, lon)
    X = clim.basis(np.asarray(times), np.asarray(lon, float))          # (n, 35)
    mu = np.einsum("nb,nbk->nk", X, tab["mu"][p])
    lsd = 0.5 * np.einsum("nb,nbk->nk", X, tab["logvar"][p])
    return np.stack([np.clip(mu[:, 0], 0, 1), lsd[:, 0], mu[:, 1], mu[:, 2]], 1).astype(np.float32)


def overlay(src, dst, tabf, chain=False):
    """chain (V3 s1.16, opt-in): src may itself be an overlay; its base_npz is kept and the new columns go after its cond,
    as add_stability_clim_feature.py does. Off = as before (an overlay src is refused)."""
    from tempest.generator.train import _load
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    with np.load(src) as h:
        base = str(h["base_npz"]) if "base_npz" in h.files else os.path.abspath(src)
    if base != os.path.abspath(src) and not chain:
        raise SystemExit("src is itself an overlay: pass the full dataset (or --chain)")
    tab = dict(np.load(tabf))
    z = _load(src)
    names = [str(x) for x in z["cond_names"]]
    assert not set(CC_NAMES) & set(names)
    cond = np.asarray(z["cond"])
    v = values(tab, cond[:, names.index("lat")], cond[:, names.index("lon")], np.asarray(z["row_time"]))
    assert np.isfinite(v).all()
    np.savez(dst, base_npz=np.array(base), cond=np.concatenate([cond, v], 1).astype(cond.dtype), cond_names=np.array(names + CC_NAMES))
    print(f"wrote {dst}: {len(v)} rows + {CC_NAMES}; means {np.round(v.mean(0), 3)} sds {np.round(v.std(0), 3)}")


def _selftest():
    rng = np.random.default_rng(0)
    t = np.arange("2001-01-01T00", "2004-01-01T00", 25, dtype="datetime64[h]")   # one sample a day stepping an hour, as the store
    lon = 30.0
    doy = (t.astype("datetime64[s]").astype(np.int64) / 86400.0) % 365.2425 / 365.2425 * 2 * np.pi
    y = np.stack([0.5 + 0.2 * np.cos(doy), 6 + 0.5 * np.sin(doy), 1 + 0 * doy], 1) + rng.normal(0, 0.05, (len(t), 3))
    c = clim.fit(t, np.full(len(t), lon), y, last_year=2003)
    tab = {"mu": c["mu"][None], "logvar": c["logvar"][None], "lat": np.array([10.0]), "lon": np.array([lon]), "last": np.array(2003)}
    global LAST
    LAST, keep = 2003, LAST
    try:   # audit AUD-122
        v = values(tab, np.array([11.0]), np.array([31.0]), np.array(["2010-01-01T00"], "datetime64[h]"))
    finally:
        LAST = keep
    assert abs(v[0, 0] - 0.7) < 0.03 and abs(v[0, 2] - 6.0) < 0.05 and abs(v[0, 1] - np.log(0.05)) < 0.3, v
    assert nearest({"lat": np.array([0.0, 50.0]), "lon": np.array([179.5, 0.0])}, [1.0], [-179.5])[0] == 0   # dateline wrap


if __name__ == "__main__":
    _selftest()
    if len(sys.argv) < 2:
        print("selftest ok")
    elif sys.argv[1] == "fit":
        fit(sys.argv[2])
    else:
        overlay(*sys.argv[2:5], chain="--chain" in sys.argv[5:])

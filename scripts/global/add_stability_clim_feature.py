"""V3 E7 (V3_FINAL_PLAN §4 C8): near-surface stability climatology as generator inputs, for the 0-1 km shear gap (A4).
The global store has no sshf (D22 covers 11 site boxes only), so the stability proxy comes from the store's own 10 m and
100 m winds: the power-law shear exponent alpha = ln(U100 / U10) / ln 10 (~0.1 unstable / mixed, 0.3-0.6 stable nights)
and the 10 -> 100 m wind turning (veer, radians, Ekman / stability signature). Columns (ST_NAMES): alpha mean, alpha log SD,
veer mean, at the row's place and time (tempest.geo.clim annual x diurnal basis; the store samples one hour a day that
steps through the diurnal cycle, so every point gets every local hour). Fit on 1991-2020 only.

    python scripts/global/add_stability_clim_feature.py fit models/global/stab_clim_le2020.npz
    python scripts/global/add_stability_clim_feature.py overlay SRC.npz DST.npz models/global/stab_clim_le2020.npz

SRC may itself be an overlay (its base_npz is kept, the new columns go after its cond). Lookup = nearest store point, as
add_cloud_clim_feature (shortcut: a bench station takes its nearest point's climatology). Never overwrites.
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tempest.geo import clim  # noqa: E402
from add_cloud_clim_feature import nearest  # noqa: E402

ST_NAMES = ["st_alpha_mu", "st_alpha_lsd", "st_veer_mu"]
LAST = 2020
U_FLOOR = 0.5   # m/s: calm winds make the log ratio meaningless


def _y(u10, v10, u100, v100):
    """(days, P) winds -> (days, P, 2): alpha (clipped -0.5..1.5), veer (wrapped to -pi..pi, + = clockwise with height)."""
    s10 = np.maximum(np.hypot(u10, v10), U_FLOOR)
    s100 = np.maximum(np.hypot(u100, v100), U_FLOOR)
    alpha = np.clip(np.log(s100 / s10) / np.log(10.0), -0.5, 1.5)
    veer = np.angle(np.exp(1j * (np.arctan2(u100, v100) - np.arctan2(u10, v10))))   # meteorological azimuth difference
    return np.stack([alpha, veer], -1).astype(np.float32)


def fit(out):
    from tempest.geo import global_store as gs
    if os.path.exists(out):
        raise SystemExit(f"{out} exists: never overwritten")
    pts = gs.points()
    ms = gs.months(1991, LAST)
    assert ms and int(ms[-1][:4]) <= LAST
    P = len(pts["lat"])
    cap = 31 * len(ms)                                  # preallocate (no concatenate peak); trimmed to the filled days
    t = np.empty(cap, "datetime64[s]"); y = np.empty((cap, P, 2), np.float32); k = 0
    for name in ms:
        m = gs.month(name)
        n = len(m["valid_time"])
        t[k:k + n] = np.asarray(m["valid_time"], "datetime64[s]")
        y[k:k + n] = _y(m["u10"], m["v10"], m["u100"], m["v100"])
        k += n
    t, y = t[:k], y[:k]
    mu = np.zeros((P, 35, 2), np.float32); lv = np.zeros_like(mu)
    for p in range(P):
        c = clim.fit(t, np.full(len(t), pts["lon"][p]), y[:, p], last_year=LAST)
        mu[p], lv[p] = c["mu"], c["logvar"]
    np.savez(out, mu=mu, logvar=lv, lat=pts["lat"], lon=pts["lon"], last=np.array(LAST), months=np.array([ms[0], ms[-1]]))
    print(f"wrote {out}: {P} points, {len(t):,} days {ms[0]}..{ms[-1]}; alpha mean {y[..., 0].mean():.3f}, veer mean {y[..., 1].mean():.3f}")


def values(tab, lat, lon, times):
    """-> (n, 3) float32 ST_NAMES at the rows' nearest store point and times."""
    if int(tab["last"]) > LAST:
        raise SystemExit("stability climatology fit past 2020: DEV leak")
    p = nearest(tab, lat, lon)
    X = clim.basis(np.asarray(times), np.asarray(lon, float))
    mu = np.einsum("nb,nbk->nk", X, tab["mu"][p])
    lsd = 0.5 * np.einsum("nb,nbk->nk", X, tab["logvar"][p])
    return np.stack([mu[:, 0], lsd[:, 0], mu[:, 1]], 1).astype(np.float32)


def overlay(src, dst, tabf):
    from tempest.generator.train import _load
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    with np.load(src) as h:
        base = str(h["base_npz"]) if "base_npz" in h.files else os.path.abspath(src)
    tab = dict(np.load(tabf))
    z = _load(src)
    names = [str(x) for x in z["cond_names"]]
    assert not set(ST_NAMES) & set(names)
    cond = np.asarray(z["cond"])
    v = values(tab, cond[:, names.index("lat")], cond[:, names.index("lon")], np.asarray(z["row_time"]))
    assert np.isfinite(v).all()
    np.savez(dst, base_npz=np.array(base), cond=np.concatenate([cond, v], 1).astype(cond.dtype), cond_names=np.array(names + ST_NAMES))
    print(f"wrote {dst}: {len(v)} rows + {ST_NAMES}; means {np.round(v.mean(0), 3)} sds {np.round(v.std(0), 3)}")


def _selftest():
    # alpha / veer from a known profile: U100 = U10 * 10^0.2, rotated 0.3 rad clockwise
    u10, v10 = np.array([[0.0]]), np.array([[5.0]])
    s = 5.0 * 10 ** 0.2
    a = _y(u10, v10, np.array([[s * np.sin(0.3)]]), np.array([[s * np.cos(0.3)]]))
    assert abs(a[0, 0, 0] - 0.2) < 1e-5 and abs(a[0, 0, 1] - 0.3) < 1e-5, a
    w = _y(np.array([[0.0]]), np.array([[-5.0]]), np.array([[-0.1]]), np.array([[-5.0]]))   # across the +-pi cut: small turn
    assert abs(w[0, 0, 1]) < 0.05, w
    assert _y(np.zeros((1, 1)), np.zeros((1, 1)), np.zeros((1, 1)), np.zeros((1, 1)))[0, 0, 0] == 0   # calm -> 0, finite
    # diurnal recovery: alpha high at local night, low at local noon
    rng = np.random.default_rng(0)
    t = np.arange("2001-01-01T00", "2004-01-01T00", 25, dtype="datetime64[h]")
    lon = 45.0
    lst = ((t.astype("datetime64[s]").astype(np.int64) % 86400) / 3600.0 + lon / 15.0) % 24
    y = np.stack([0.3 + 0.15 * np.cos(2 * np.pi * lst / 24), 0.2 + 0 * lst], 1) + rng.normal(0, 0.03, (len(t), 2))
    c = clim.fit(t, np.full(len(t), lon), y, last_year=2003)
    tab = {"mu": c["mu"][None], "logvar": c["logvar"][None], "lat": np.array([10.0]), "lon": np.array([lon]), "last": np.array(2003)}
    global LAST
    LAST, keep = 2003, LAST
    try:
        v = values(tab, np.array([10.5, 10.5]), np.array([45.0, 45.0]), np.array(["2010-06-01T21", "2010-06-01T09"], "datetime64[h]"))
    finally:
        LAST = keep
    assert abs(v[0, 0] - 0.45) < 0.03 and abs(v[1, 0] - 0.15) < 0.03 and abs(v[0, 2] - 0.2) < 0.02, v   # 21 UTC = 00 LST at 45 E
    assert abs(v[0, 1] - np.log(0.03)) < 0.3, v
    try:
        values(dict(tab, last=np.array(2021)), np.array([10.0]), np.array([45.0]), np.array(["2010-06-01T21"], "datetime64[h]"))
        raise AssertionError("fit past 2020 accepted")
    except SystemExit:
        pass


if __name__ == "__main__":
    _selftest()
    if len(sys.argv) < 2:
        print("selftest ok")
    elif sys.argv[1] == "fit":
        fit(sys.argv[2])
    else:
        overlay(*sys.argv[2:5])

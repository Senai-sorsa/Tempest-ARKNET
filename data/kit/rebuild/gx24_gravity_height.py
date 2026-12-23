"""GX24: does the pipeline's height convention (geopotential -> geometric with a spherical g0 law, to_heights.geometric_height)
bias the height above ground, against GRUAN GPS altitude? Arm A = the pipeline law; arm B = WGS84 latitude-aware normal gravity
(thermo.gravity_wgs84). DEV 2022-23 GRUAN RS41 only. MASTER_PLAN 0fi.

Height above ground at the GPS AGL levels 5/10/15/20 km: each arm converts GRUAN alt_gph (geopotential m) at that level and at
the launch, and the AGL error is arm minus GPS. Station-block bootstrap for the |bias| difference.
"""
import glob, os, sys
import numpy as np
import h5py

from tempest.profiles.thermo import G0, WGS84_A, WGS84_F, WGS84_M, gravity_wgs84
from tempest.profiles.to_heights import geometric_height

LEV = (5000.0, 10000.0, 15000.0, 20000.0)


def geom_wgs84(gph, lat):
    """Geopotential height (m, = Phi / G0) -> height above the ellipsoid (m), solving int_0^h g_wgs84(lat, h') dh' = G0 gph."""
    s2 = np.sin(np.radians(lat)) ** 2; c = 2 / WGS84_A * (1 + WGS84_F + WGS84_M - 2 * WGS84_F * s2)
    g0 = gravity_wgs84(lat, 0.0); target = G0 * np.asarray(gph, float); h = target / g0
    for _ in range(6):   # Newton on F(h) = g0 (h - c h^2 / 2 + h^3 / a^2) - target
        h = h - (g0 * (h - c * h ** 2 / 2 + h ** 3 / WGS84_A ** 2) - target) / gravity_wgs84(lat, h)
    return h


def one(f):
    with h5py.File(f, "r") as d:   # h5py: ~200x faster than xarray on these files
        alt, gph, la = (d[k][:].astype(float) for k in ("alt_amsl", "alt_gph", "lat"))
    la = la[np.isfinite(la) & (np.abs(la) <= 90)]
    if not len(la): return None
    lat = float(np.median(la))
    ok = np.isfinite(alt) & np.isfinite(gph) & (np.abs(alt) < 1e5) & (np.abs(gph) < 1e5)   # drop fill values
    if ok.sum() < 100: return None
    alt, gph = alt[ok], gph[ok]
    k = np.argsort(alt); alt, gph = alt[k], gph[k]
    agl = alt - alt[0]
    if agl[-1] < LEV[0]: return None
    out = []
    for L in LEV:
        if agl[-1] < L: out.append((np.nan, np.nan)); continue
        g = np.interp(L, agl, gph)
        a = geometric_height(g * G0) - geometric_height(gph[0] * G0) - L
        b = geom_wgs84(g, lat) - geom_wgs84(gph[0], lat) - L
        out.append((a, b))
    return lat, np.array(out)


def selftest():
    for lat in (0.0, 45.0, 80.0):   # round trip: h -> geopotential by numeric integration -> h
        h = np.linspace(0, 20000, 20001); phi = np.concatenate([[0], np.cumsum(0.5 * (gravity_wgs84(lat, h[1:]) + gravity_wgs84(lat, h[:-1])))])
        assert abs(geom_wgs84(phi[-1] / G0, lat) - 20000) < 1e-3, lat
    assert abs(geometric_height(0.0)) < 1e-9
    print("selftest ok")


def main():
    selftest()
    files = sorted(f for f in glob.glob("data/raw/dl_gruan/RS41-GDP.1/*/202[23]/*.nc"))   # DEV years only
    st, la, E = [], [], []
    for i, f in enumerate(files):
        try: r = one(f)
        except Exception as e: print("skip", os.path.basename(f), type(e).__name__); continue
        if r is None: continue
        st.append(f.replace("\\", "/").split("/")[-3]); la.append(r[0]); E.append(r[1])
        if i % 500 == 0: print(f"{i}/{len(files)}", flush=True)
    st, la, E = np.array(st), np.array(la), np.array(E)   # E (N, 4 levels, 2 arms)
    print(f"profiles {len(st)} at {len(np.unique(st))} stations")
    us = np.unique(st)
    S = {u: (np.nanmedian(la[st == u]), np.nanmean(E[st == u], 0)) for u in us}   # station mean bias (4, 2)
    print("station  lat   " + "  ".join(f"{int(L/1000)}km g0/wgs" for L in LEV))
    for u in us:
        print(f"{u:10s} {S[u][0]:+6.1f} " + "  ".join(f"{S[u][1][j,0]:+6.1f}/{S[u][1][j,1]:+6.1f}" for j in range(4)))
    rng = np.random.default_rng(0)
    for name, sel in [("high |lat|>=50", [u for u in us if abs(S[u][0]) >= 50]), ("low |lat|<=30", [u for u in us if abs(S[u][0]) <= 30]), ("all", list(us))]:
        if not sel: continue
        M = np.array([S[u][1] for u in sel])   # (n_st, 4, 2)
        for j, L in enumerate(LEV):
            m = M[:, j]; m = m[np.isfinite(m).all(1)]
            if not len(m): continue
            dlt = np.abs(m[:, 1]) - np.abs(m[:, 0])
            bs = [np.mean(dlt[rng.integers(0, len(m), len(m))]) for _ in range(2000)]
            print(f"{name:15s} {int(L/1000):2d} km  n_st {len(m):2d}  mean|bias| g0 {np.mean(np.abs(m[:,0])):5.1f} m  wgs {np.mean(np.abs(m[:,1])):5.1f} m"
                  f"  diff {dlt.mean():+5.1f} [{np.percentile(bs,2.5):+5.1f},{np.percentile(bs,97.5):+5.1f}]")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["--selftest"] else main()

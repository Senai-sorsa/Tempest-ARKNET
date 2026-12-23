"""FR-9 / R14-S1: radiosonde ascents scored as flights (read-only).

Each DEV-2023 IGRA2 ascent (non-holdout, with elapsed time ETIME and winds to 10 km AGL) is a vehicle with an exactly
known timing t(z). Truth drift = integral of the measured wind over t(z); member drift = the same integral over each
climate member's u, v (global_atmosphere, n members, at the station and nominal launch hour), so only the wind differs.
Scores at 5 and 10 km AGL: PIT of east / north drift, multivariate (Mahalanobis) rank coverage at 50 / 90 %, energy score.
Arms: tables (shipped), flight (subgrid="raw" added on the members, as api does), tables seed 1 (twin).
Time-to-10 km is not scored: the members carry no w (PROFILE = u, v, T, RH).

    python -E -P -W ignore data/kit/rebuild/fr9_balloon_flights.py run --n 400 --tag dev23
    python -E -P -W ignore data/kit/rebuild/fr9_balloon_flights.py selfcheck
"""
import argparse
import glob
import io
import os
import sys
import zipfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
IGRA = os.path.join(ROOT, "data", "raw", "dl_igra2_c8")
OUT = os.path.dirname(os.path.abspath(__file__))
YEAR = 2023                      # DEV year; 2022 skipped on purpose (Mode F balloon test year gate)
ZS = np.arange(0.0, 10000.1, 50.0)
CHECK_KM = (5000.0, 10000.0)


def _num(s):
    s = s.strip()
    return np.nan if (not s or s in ("-9999", "-8888")) else float(s)


def parse(text, year=YEAR):
    """IGRA2 data text -> list of ascents dict(id, lat, lon, when, z, t, u, v) for `year` (z m MSL, t s)."""
    out, cur = [], None
    for line in text.splitlines():
        if line.startswith("#"):
            cur = None
            if int(line[13:17]) != year or line[26:28] == "99":
                continue
            cur = dict(id=line[1:12], lat=float(line[55:62]) / 1e4, lon=float(line[63:71]) / 1e4,
                       when=f"{line[13:17]}-{line[18:20]}-{line[21:23]}T{line[24:26]}:00Z", rows=[])
            out.append(cur)
        elif cur is not None:
            et, gph, wd, ws = _num(line[3:8]), _num(line[16:21]), _num(line[40:45]), _num(line[46:51])
            if line[1] == "1":
                cur["sfc"] = gph
            if np.isfinite(et) and et >= 0 and np.isfinite(gph):
                cur["rows"].append((int(et) // 100 * 60 + int(et) % 100, gph, wd, ws / 10.0 if np.isfinite(ws) else np.nan))
    return out


def truth(a, max_gap=1500.0):
    """Ascent -> (t on ZS AGL, u, v on ZS) or None when ETIME / wind coverage is too thin."""
    if not np.isfinite(a.get("sfc", np.nan)) or len(a["rows"]) < 10:
        return None
    r = np.array(a["rows"], float); r = r[np.argsort(r[:, 1])]
    z = r[:, 1] - a["sfc"]; t = r[:, 0]
    if z.max() < ZS[-1] or np.any(np.diff(t) < 0):
        return None
    w = np.isfinite(r[:, 2]) & np.isfinite(r[:, 3]) & (z >= 0)
    zw = z[w]
    if len(zw) < 8 or zw.min() > 500 or zw.max() < ZS[-1] or np.diff(np.r_[0.0, zw, ZS[-1]]).max() > max_gap:
        return None
    th = np.radians(r[w, 2]); u = -r[w, 3] * np.sin(th); v = -r[w, 3] * np.cos(th)
    return np.interp(ZS, z, t), np.interp(ZS, zw, u), np.interp(ZS, zw, v)


def drift(tz, u, v):
    """Drift (km east, km north) at CHECK_KM for wind (..., len(ZS)) along timing tz (len(ZS)). Trapezoid in time."""
    dt = np.diff(tz)
    de = np.cumsum(0.5 * (u[..., 1:] + u[..., :-1]) * dt, -1); dn = np.cumsum(0.5 * (v[..., 1:] + v[..., :-1]) * dt, -1)
    i = [int(np.searchsorted(ZS, h)) - 1 for h in CHECK_KM]
    return np.stack([de[..., i], dn[..., i]], -1) / 1e3          # (..., len(CHECK_KM), 2)


def scores(m, y):
    """m (n_members, 2) and y (2,) -> PIT east, PIT north, Mahalanobis rank (0-1), energy score (km)."""
    pit = [(np.sum(m[:, k] < y[k]) + 0.5 * np.sum(m[:, k] == y[k])) / len(m) for k in range(2)]
    mu = m.mean(0); ci = np.linalg.pinv(np.cov(m.T)); d = lambda x: np.einsum("...i,ij,...j->...", x - mu, ci, x - mu)
    rank = np.mean(d(m) < d(y))
    es = np.mean(np.linalg.norm(m - y, axis=1)) - 0.5 * np.mean(np.linalg.norm(m[:, None] - m[None], axis=2))
    return pit[0], pit[1], rank, es


def members(a, seed, n, flight):
    from tempest_arknet import api
    from tempest.profiles.to_heights import HEIGHTS
    df, _ = api.global_atmosphere(a["lat"], a["lon"], a["when"], n=n, seed=seed)
    x = df.to_numpy(np.float64); nh = len(HEIGHTS)
    H = np.r_[0.0, HEIGHTS.astype(float)]
    u = np.stack([np.interp(ZS, H, np.r_[r[0], r]) for r in x[:, :nh]])        # 10 m value held to the ground
    v = np.stack([np.interp(ZS, H, np.r_[r[0], r]) for r in x[:, nh:2 * nh]])
    if flight:
        from tempest_arknet import subgrid as sg
        c = sg.add({"u": u, "v": v}, ZS, seed, "raw"); u, v = c["u"], c["v"]
    return u, v


def load(n, rng):
    from tempest.geo.holdout import locked_mask
    files = sorted(glob.glob(os.path.join(IGRA, "*-data.txt.zip"))); rng.shuffle(files)
    picked = []
    for f in files:
        with zipfile.ZipFile(f) as z:
            text = io.TextIOWrapper(z.open(z.namelist()[0]), encoding="latin-1").read()
        asc = [a for a in parse(text) if a["rows"]]
        if not asc or bool(np.any(locked_mask(np.array([asc[0]["lat"]]), np.array([asc[0]["lon"]])))):
            continue
        ok = [(a, tr) for a in (asc[i] for i in rng.permutation(len(asc))) if (tr := truth(a)) is not None][:2]
        picked += ok
        if len(picked) >= n:
            break
    return picked[:n]


def run(a):
    rng = np.random.default_rng(a.seed)
    fl = load(a.n, rng)
    print(f"flights {len(fl)} at {len(set(x['id'] for x, _ in fl))} stations (2023, non-holdout, ETIME + wind to 10 km)", flush=True)
    arms = {"tables": (0, False), "flight": (0, True), "tables_s1": (1, False)}
    res = {k: [] for k in arms}; sid = []
    for j, (asc, (tz, uo, vo)) in enumerate(fl):
        y = drift(tz, uo, vo)
        for k, (sd, flt) in arms.items():
            u, v = members(asc, sd * 100003 + j if a.per_flight_seed else sd, a.members, flt)   # per-flight: no common random numbers across flights
            m = drift(tz, u, v)
            res[k].append([scores(m[:, c], y[c]) for c in range(len(CHECK_KM))])
        sid.append(asc["id"])
        if j % 50 == 0:
            print(f"  {j}/{len(fl)}  truth drift 10 km {np.hypot(*y[1]):.1f} km", flush=True)
    sid = np.array(sid); us = np.unique(sid); b = np.random.default_rng(7)
    boots = [np.concatenate([np.flatnonzero(sid == s) for s in b.choice(us, len(us))]) for _ in range(2000)]
    R = {k: np.array(v) for k, v in res.items()}                    # (flights, checks, 4)
    for c, h in enumerate(CHECK_KM):
        print(f"\n== drift at {h / 1e3:.0f} km AGL ==")
        for k, r in R.items():
            pe, pn, rk, es = r[:, c].T
            tails = [np.mean(p < 0.05) for p in (pe, pn)] + [np.mean(p > 0.95) for p in (pe, pn)]
            print(f"  {k:10s} cov50 {np.mean(rk <= 0.5):.3f} cov90 {np.mean(rk <= 0.9):.3f}  PIT<5% E/N {tails[0]:.3f}/{tails[1]:.3f}"
                  f"  >95% E/N {tails[2]:.3f}/{tails[3]:.3f}  meanPIT E/N {pe.mean():.3f}/{pn.mean():.3f}  ES {es.mean():.2f} km")
        rat = R["flight"][:, c, 3].sum() / R["tables"][:, c, 3].sum()
        bt = np.array([R["flight"][i, c, 3].sum() / R["tables"][i, c, 3].sum() for i in boots])
        print(f"  ES flight/tables {rat:.4f}  95% CI [{np.quantile(bt, .025):.4f}, {np.quantile(bt, .975):.4f}] (station-block)")
    np.savez(os.path.join(OUT, f"fr9_{a.tag}.npz"), sid=sid, **R)


def _check():
    a = dict(rows=[(0, 100, 270, 10.0), (100, 600, 270, 10.0)] + [(i * 200, 100 + i * 1000, 270, 10.0) for i in range(2, 13)],
             sfc=100.0)
    tz, u, v = truth(a)
    assert np.allclose(u, 10.0) and np.allclose(v, 0.0)          # wind from 270 (west) blows east
    d = drift(tz, u, v)
    assert abs(d[1, 0] - 10.0 * tz[-1] / 1e3) < 1e-6 and abs(d[1, 1]) < 1e-9
    rng = np.random.default_rng(0); m = rng.standard_normal((199, 2))   # small: scores() has an O(n^2) energy term
    rk = np.array([scores(m, rng.standard_normal(2))[2] for _ in range(1500)])
    assert abs(np.mean(rk <= 0.9) - 0.9) < 0.04, np.mean(rk <= 0.9)
    hdr = "#USM00099999 2023 01 01 00 2300    2 " + "ncdc-gts".ljust(8) + " " + "".ljust(8) + " " + f"{400000:7d} {-1000000:8d}"
    lvl = lambda t1, et, gph: f"{t1}0 {et:>5} {50000:6d} {gph:>5}B-9999 -9999 -9999   270   100"
    txt = "\n".join([hdr, lvl(2, "-9999", "100").replace("20 ", "21 ", 1), lvl(2, "1040", "5500")]) + "\n"
    p = parse(txt)
    assert len(p) == 1 and p[0]["sfc"] == 100 and p[0]["rows"] == [(640, 5500.0, 270.0, 10.0)] and p[0]["lat"] == 40.0, p
    print("fr9 self-check ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run"); r.add_argument("--n", type=int, default=400); r.add_argument("--members", type=int, default=99)
    r.add_argument("--seed", type=int, default=0); r.add_argument("--tag", default="dev23")
    r.add_argument("--per-flight-seed", action="store_true")
    sp.add_parser("selfcheck")
    a = ap.parse_args()
    _check() if a.cmd == "selfcheck" else run(a)

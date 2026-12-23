"""FR-14 R10-S2 (2026-12-11): design-envelope members from real balloon shear statistics. Read-only kit. Pass rule in
docs/plans/FINISHING_PLAN.md (FR-14, R10-S2).

Statistic: shear buildup |V(h + D) - V(h)| (vector wind difference) over depth D in {0.5, 1, 2, 4} km, base h on the GRUAN
height grid 1-16 km, from GRUAN profiles (data/gruan_heights, non-holdout, years <= 2023 read).
Envelope: the p95 / p99 of that statistic per (D, 2 km base-height bin, cell); cell = one of the variants
  global   one cell
  lat      |lat| < 23.5 / 23.5-55 / > 55
  latseas  lat band x half-year (warm / cold by hemisphere)
Choose the variant on VAL 2020-21 (fit <= 2019), refit <= 2021, score once on DEV 2022-23: exceedance rate of each envelope.
Members: envelope_member() adds the envelope buildup at a chosen base height to a mean profile, along the mean wind,
as a linear ramp or a 1-cos shape over D (same total buildup), then held above. Labelled design cases, not forecasts.

  python -E -P -W ignore data/kit/rebuild/fr14_envelope.py check
  python -E -P -W ignore data/kit/rebuild/fr14_envelope.py run
"""
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.getcwd())
DEPTHS = (500.0, 1000.0, 2000.0, 4000.0)
HBINS = np.arange(1000.0, 18001.0, 2000.0)               # base-height bin edges 1-17 km
QS = (0.95, 0.99)
VARIANTS = ("global", "lat", "latseas")
PRODUCT = "RS"          # file prefix kept; variant 2: "RS41" (RS92-GDP years carry ~35 % more 0.5 km shear, an instrument regime)


def gruan():
    from tempest.ingest.gruan_to_heights import load
    from tempest.geo.holdout import locked_mask
    out = {k: [] for k in ("time", "lat", "u", "v")}
    H = None
    for f in sorted(glob.glob("data/gruan_heights/*.npz")):
        if not os.path.basename(f).startswith(PRODUCT):
            continue
        d = load(f)
        y = d["time"].astype("datetime64[Y]").astype(int) + 1970
        k = (y <= 2023) & ~locked_mask(np.asarray(d["lat"], float), np.asarray(d["lon"], float))
        if not k.any():
            continue
        H = np.asarray(d["heights"], float) if H is None else H
        assert np.array_equal(H, d["heights"])
        for c in ("time", "lat"):
            out[c].append(np.asarray(d[c])[k])
        for c in ("u", "v"):
            out[c].append(np.asarray(d[c], float)[k])
    g = {c: np.concatenate(v) for c, v in out.items()}
    g["year"] = g["time"].astype("datetime64[Y]").astype(int) + 1970
    g["month"] = g["time"].astype("datetime64[M]").astype(int) % 12 + 1
    g["H"] = H
    return g


def buildups(g, D):
    """-> (launch, base) |dV| over depth D for bases on the grid with h + D also on the grid; NaN where missing."""
    H = g["H"]
    base = [i for i, h in enumerate(H) if HBINS[0] <= h < HBINS[-1] and np.any(np.isclose(H, h + D))]
    top = [int(np.flatnonzero(np.isclose(H, H[i] + D))[0]) for i in base]
    du = g["u"][:, top] - g["u"][:, base]
    dv = g["v"][:, top] - g["v"][:, base]
    return np.hypot(du, dv), H[base]


def cell(g, variant):
    if variant == "global":
        return np.zeros(len(g["lat"]), int)
    a = np.abs(g["lat"])
    band = np.digitize(a, [23.5, 55.0])
    if variant == "lat":
        return band
    warm = np.where(g["lat"] >= 0, (g["month"] >= 4) & (g["month"] <= 9), (g["month"] <= 3) | (g["month"] >= 10))
    return band * 2 + warm.astype(int)


def envelope(x, hb, c, keep):
    """x (launch, base), hb base heights, c cell per launch, keep mask -> {(cell, hbin): (p95, p99)}."""
    hbin = np.digitize(hb, HBINS) - 1
    env = {}
    for ci in np.unique(c[keep]):
        for b in np.unique(hbin):
            v = x[np.ix_(keep & (c == ci), hbin == b)].ravel()
            v = v[np.isfinite(v)]
            if v.size >= 200:
                env[(int(ci), int(b))] = tuple(np.quantile(v, QS))
    return env


def rates(x, hb, c, keep, env):
    """exceedance rate of p95 / p99 pooled over the cells and bins that have an envelope; per-group detail."""
    hbin = np.digitize(hb, HBINS) - 1
    n = np.zeros(2)
    e = np.zeros(2)
    per = {}
    for (ci, b), q in env.items():
        v = x[np.ix_(keep & (c == ci), hbin == b)].ravel()
        v = v[np.isfinite(v)]
        if v.size == 0:
            continue
        k = np.array([(v > q[0]).sum(), (v > q[1]).sum()], float)
        n += v.size
        e += k
        per[(ci, b)] = (k / v.size, v.size)
    return e / np.maximum(n, 1), per


def score(g, variant, fit_to, eval_years):
    c = cell(g, variant)
    fit = g["year"] <= fit_to
    ev = np.isin(g["year"], eval_years)
    out = {}
    for D in DEPTHS:
        x, hb = buildups(g, D)
        env = envelope(x, hb, c, fit)
        r, per = rates(x, hb, c, ev, env)
        worst = max((abs(p[0][0] - 0.05) / 0.05 + abs(p[0][1] - 0.01) / 0.01) for p in per.values()) if per else np.inf
        out[D] = (r, worst, env, per)
    return out


def ok_rate(r):
    return 0.035 <= r[0] <= 0.065 and 0.005 <= r[1] <= 0.016


def envelope_member(H, mu_u, mu_v, h_star, D, buildup, shape="ramp"):
    """mean profile + a buildup of size `buildup` (m/s) over [h_star, h_star + D] along the mean wind at h_star, held above."""
    i = int(np.argmin(np.abs(H - h_star)))
    sp = np.hypot(mu_u[i], mu_v[i])
    eu, ev = (mu_u[i] / sp, mu_v[i] / sp) if sp > 0.1 else (1.0, 0.0)
    s = np.clip((H - h_star) / D, 0, 1)
    f = s if shape == "ramp" else 0.5 * (1 - np.cos(np.pi * s))
    return mu_u + buildup * f * eu, mu_v + buildup * f * ev


def run():
    g = gruan()
    print(f"GRUAN {PRODUCT}* non-holdout launches <= 2023: {len(g['lat'])}; years {g['year'].min()}-{g['year'].max()}", flush=True)
    best = None
    for vnt in VARIANTS:
        sc = score(g, vnt, 2019, [2020, 2021])
        worst = max(s[1] for s in sc.values())
        allok = all(ok_rate(s[0]) for s in sc.values())
        print(f"  VAL {vnt:8s} " + " | ".join(f"D {D/1e3:.1f} km p95 {s[0][0]:.3f} p99 {s[0][1]:.3f}" for D, s in sc.items())
              + f"  worst cell dev {worst:.2f} -> {'ok' if allok else 'out'}", flush=True)
        if best is None or (allok, -worst) > (best[1], -best[2]):
            best = (vnt, allok, worst)
    vnt = best[0]
    print(f"chosen on VAL: {vnt}", flush=True)
    sc = score(g, vnt, 2021, [2022, 2023])
    passed = True
    for D, (r, worst, env, per) in sc.items():
        ok = ok_rate(r)
        passed &= ok
        print(f"DEV D {D/1e3:.1f} km: exceed p95 {r[0]:.3f} p99 {r[1]:.3f} (cells {len(per)}, worst cell dev {worst:.2f}) -> {'PASS' if ok else 'FAIL'}")
        print("   envelope (refit <= 2021) p95 / p99 m/s by base bin: " + "; ".join(
            f"c{ci} {HBINS[b]/1e3:.0f}-{HBINS[b+1]/1e3:.0f} km {q[0]:.1f}/{q[1]:.1f}" for (ci, b), q in sorted(env.items())), flush=True)
    print(f"verdict: {'PASS' if passed else 'FAIL'}", flush=True)


def _check():
    rng = np.random.default_rng(0)
    H = np.array([1000.0, 1500, 2000, 3000, 4000, 5000, 6000])
    g = {"H": H, "u": rng.standard_normal((5000, H.size)), "v": np.zeros((5000, H.size)), "lat": rng.uniform(-80, 80, 5000),
         "month": rng.integers(1, 13, 5000), "year": np.where(np.arange(5000) < 4000, 2010, 2022)}
    x, hb = buildups(g, 1000.0)
    assert np.allclose(x[:, 0], np.abs(g["u"][:, 2] - g["u"][:, 0])) and hb[0] == 1000
    c = cell(g, "lat")
    assert set(np.unique(c)) <= {0, 1, 2} and cell(g, "latseas").max() <= 5
    sc = score(g, "global", 2021, [2022])
    for D, s in sc.items():
        if s[2]:
            assert abs(s[0][0] - 0.05) < 0.02 and abs(s[0][1] - 0.01) < 0.01, (D, s[0])
    mu = np.full(H.size, 10.0)
    for shp in ("ramp", "1cos"):
        u, v = envelope_member(H, mu, np.zeros(H.size), 2000.0, 2000.0, 15.0, shp)
        assert np.isclose(u[H >= 4000] - 10, 15).all() and np.allclose(u[H <= 2000], 10) and np.allclose(v, 0)
    print("self-check ok")


if __name__ == "__main__":
    if "--rs41" in sys.argv:
        PRODUCT = "RS41"
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        _check()
    else:
        run()

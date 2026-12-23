"""I5 score (info, read-only, CPU): GEFS 11-16 d (data/raw/gefs_rf_long, 2019, from i5_fetch_gefs_long.py) against the
ERA5 store, to test the I1 extrapolation ("near-clim by 16 d") on real long-lead data and to shape the 11-16 d router.
Rows as dp6_gefs.build_rows (300 random store points per record, seed 0), fc = GEFS. Per day bin 11..16 x var x band:
CRPS of the clim Gaussian (clim_1deg_le2015), the raw forecast (MAE), arm Q = dp6_G_clim and P = dp6_G with the lead input
clamped to 240 h ("Qc", "Pc"), and Q with the raw out-of-range lead input ("Qx", lead_h/240 up to 1.6). Plus the best
pooled mixture weight w of Qc vs clim per day bin (grid, fit on odd start days, CRPS on even start days).
Decision rules (set before):
  R1 if Qc/clim < 0.98 in >= 8/16 cells at days 11-13, the corrector keeps skill there: the router must ramp to clim over
     11-16 d, not cut at 10 d; else a cut at 10 d is enough.
  R2 if Qx/clim > Qc/clim + 0.01 in >= 4/16 cells (any day), the out-of-range lead input hurts: the retrain must rescale the
     lead input (already planned); else note it as harmless.
  R3 I1 extrapolation confirmed if Qc/clim at days 15-16 >= 0.97 in >= 12/16 cells."""
import os, sys
import numpy as np
import torch
sys.path[:0] = [".", "scripts/global"]
import dp6_gefs as D
from tempest.forecast import modeF_global as mg
from tempest.geo import clim_global as cg, global_store as gs

LONG = sys.argv[1] if len(sys.argv) > 1 else "data/raw/gefs_rf_long_aligned/c00"   # aligned fetch: leads that meet a store time (2026-12-11)
H = np.asarray(D.HEIGHTS)
BANDS = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}


def crps_g(mu, sd, y):
    from scipy.stats import norm
    z = (y - mu) / sd
    return sd * (z * (2 * norm.cdf(z) - 1) + 2 * norm.pdf(z) - 1 / np.sqrt(np.pi))


assert abs(crps_g(0.0, 1.0, 0.0) - (np.sqrt(2) - 1) / np.sqrt(np.pi)) < 1e-9


def rows(points=300, seed=0):
    pts = gs.points(gs.STORE)
    rng, out = np.random.default_rng(seed), []
    for f in sorted(x for x in os.listdir(LONG) if len(x) == 10 and x[:6].isdigit()):
        g = gs.hres(f[:6], LONG)
        assert int(f[:4]) <= 2019
        mgf, oro = mg.hres_month(g, pts)
        cache = {}
        for i, (s, l, vt) in enumerate(zip(np.asarray(g["start"], "datetime64[h]"), np.asarray(g["lead_h"]), np.asarray(g["valid"], "datetime64[h]"))):
            name = str(vt.astype("datetime64[M]"))
            assert name < "2024", "locked years"
            if name not in cache:
                cache.clear(); p_ = os.path.join(gs.STORE, f"{name}.npz")
                cache[name] = gs.month(name, gs.STORE, clip_rh=True) if os.path.exists(p_) else None
            e = cache[name]
            if e is None:
                continue
            j = np.flatnonzero(np.asarray(e["valid_time"], "datetime64[h]") == vt)
            if not len(j):
                continue
            p = rng.choice(len(pts["lat"]), points, replace=False)
            cat = lambda d: np.concatenate([d[v][0] for v in D.PROFILE], -1)
            fg, _ = gs.profiles(mgf, pts, p, t=slice(i, i + 1), oro_m=oro[p])
            ob, _ = gs.profiles(e, pts, p, t=slice(j[0], j[0] + 1), oro_m=oro[p])
            out.append(dict(fc=cat(fg), obs=cat(ob), lead_h=np.full(points, l, np.int16), valid=np.full(points, vt),
                            start=np.full(points, s), lat=pts["lat"][p], lon=pts["lon"][p], oro=oro[p]))
    r = {k: np.concatenate([q[k] for q in out]) for k in out[0]}
    ok = np.isfinite(r["fc"]).all(1) & np.isfinite(r["obs"]).all(1)
    return {k: v[ok] for k, v in r.items()}


r = rows()
print(f"I5 GEFS 11-16 d 2019: {len(r['lat']):,} rows, {len(np.unique(r['start']))} starts")
CLIM = cg.load("results/MF_global/clim_1deg_le2015.npz")
K = len(D.PROFILE) * D.NH
obs = r["obs"].astype(np.float64); y = obs - r["fc"]
cmu, csd = cg.predict(CLIM, r["lat"], r["lon"], np.asarray(r["valid"], "datetime64[h]"))
cmu, csd = cmu[:, :K].astype(np.float64), np.maximum(csd[:, :K], 1e-3).astype(np.float64)
C = {"clim": crps_g(cmu, csd, obs), "raw": np.abs(y)}
arms = {}
for nm, f, clamp in (("Qc", "dp6_G_clim", True), ("Pc", "dp6_G", True), ("Qx", "dp6_G_clim", False)):
    ck = torch.load(f"results/MF_global/{f}.pt", weights_only=False)
    rr = dict(r); rr["lead_h"] = np.minimum(r["lead_h"], 240) if clamp else r["lead_h"]
    mu, sd = mg.predict(ck, mg.lag_inputs(rr, False, CLIM if ck.get("clim") else None))
    arms[nm] = (mu.astype(np.float64), sd.astype(np.float64)); C[nm] = crps_g(mu, sd, y)
day = (r["lead_h"] - 1) // 24 + 1  # 246-264 -> 11 ... 361-384 -> 16
dd = list(range(11, 17))
odd = (r["start"].astype("datetime64[D]").astype(np.int64) % 2) == 1
grid = np.linspace(0, 1, 21)
r1 = r2 = r3 = 0
for vi, v in enumerate(D.PROFILE):
    for b, (lo, hi) in BANDS.items():
        cc = vi * D.NH + np.where((H >= lo) & (H < hi))[0]
        q, x, p_, rw = [], [], [], []
        for d in dd:
            j = day == d; cl = C["clim"][j][:, cc].mean()
            q.append(C["Qc"][j][:, cc].mean() / cl); x.append(C["Qx"][j][:, cc].mean() / cl)
            p_.append(C["Pc"][j][:, cc].mean() / cl); rw.append(C["raw"][j][:, cc].mean() / cl)
        q, x = np.array(q), np.array(x)
        r1 += (q[:3] < 0.98).sum() >= 2
        r2 += (x > q + 0.01).any()
        r3 += (q[-2:] >= 0.97).all()
        print(f"{v}{b:5s} Qc/clim " + " ".join(f"{t:.3f}" for t in q) + " | Qx " + " ".join(f"{t:.3f}" for t in x)
              + " | Pc " + " ".join(f"{t:.2f}" for t in p_) + f" | raw d11 {rw[0]:.2f}")
# pooled best mixture weight of Qc vs clim per day (members from the 2-Gaussian mixture; CRPS via the D5 terms form)
from scipy.stats import norm


def mix_crps(w, m1, s1, m2, s2, yy):
    """CRPS of w N(m1,s1) + (1-w) N(m2,s2) at yy (closed form)."""
    A = lambda m, s: s * (2 * norm.pdf(m / s) + (m / s) * (2 * norm.cdf(m / s) - 1))
    e = w * A(yy - m1, s1) + (1 - w) * A(yy - m2, s2)
    bb = w * w * A(0 * m1, np.sqrt(2) * s1) + (1 - w) ** 2 * A(0 * m2, np.sqrt(2) * s2) + 2 * w * (1 - w) * A(m1 - m2, np.sqrt(s1 ** 2 + s2 ** 2))
    return e - 0.5 * bb


assert np.allclose(mix_crps(1.0, 0.3, 1.2, 0.0, 1.0, np.array(1.0)), crps_g(0.3, 1.2, 1.0))
mq, sq = arms["Qc"]; cm_y = cmu - r["fc"]  # clim in the residual frame
print("pooled best weight on Qc vs clim (fit odd start days, scored even days):")
for d in dd:
    jf, js = (day == d) & odd, (day == d) & ~odd
    fit = [mix_crps(w, mq[jf], sq[jf], cm_y[jf], csd[jf], y[jf]).mean() for w in grid]
    w = grid[int(np.argmin(fit))]
    s_w = mix_crps(w, mq[js], sq[js], cm_y[js], csd[js], y[js]).mean(); s_c = C["clim"][js].mean(); s_q = C["Qc"][js].mean()
    print(f"  day {d}: w {w:.2f} | even-day CRPS mix/clim {s_w / s_c:.4f}, Qc/clim {s_q / s_c:.4f}")
print(f"R1 cells with Qc/clim < 0.98 on >= 2 of days 11-13: {r1}/16 -> {'RAMP over 11-16 d' if r1 >= 8 else 'cut at 10 d is enough'}")
print(f"R2 cells where the raw lead input hurts (> +0.01): {r2}/16 -> {'rescale lead input (needed)' if r2 >= 4 else 'harmless'}")
print(f"R3 cells with Qc/clim >= 0.97 on days 15-16: {r3}/16 -> {'I1 extrapolation CONFIRMED' if r3 >= 12 else 'I1 extrapolation NOT confirmed'}")

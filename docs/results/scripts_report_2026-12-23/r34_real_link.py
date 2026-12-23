"""Round 6: how long real balloon departures last (all years 1991-2021, locked stations left out). Departure = value minus the
station's own day-of-year mean (2 harmonics) and the year's... nothing else: the same thing a climate member draws.
Lag 1 and 10 days, u v T at 10, 16, 22, 30 km, by belt, median over stations. Compare r32_window.log."""
import sys, glob, os
import numpy as np
sys.path.insert(0, ".")
from tempest.geo import holdout
rng = np.random.default_rng(0); files = sorted(glob.glob("data/igra_heights/*.npz")); rng.shuffle(files); out = {}; pairs = {}; keep = []
import time; t0 = time.time()
for f in files:
    if time.time() - t0 > 75: break
    if os.path.getsize(f) < 200000: continue
    try: z = dict(np.load(f))
    except Exception: continue
    la, lo = float(np.ravel(z["lat"])[0]), float(np.ravel(z["lon"])[0])
    if bool(np.any(holdout.locked_mask(np.array([la]), np.array([lo])))): continue
    t = z["time"].astype("datetime64[h]"); ok = (t >= np.datetime64("1991-01-01")) & (t < np.datetime64("2022-01-01")) & ((t.astype(int) % 24) == 12)
    if ok.sum() < 2000: continue
    d = t[ok].astype("datetime64[D]").astype(int); d, iu = np.unique(d, return_index=True); H = np.asarray(z["heights"], float); el = float(np.ravel(z["elev"])[0])
    belt = "0-23" if abs(la) < 23.5 else "23-50" if abs(la) < 50 else "50-90"; w = 2 * np.pi * d / 365.2425
    A = np.column_stack([np.ones(len(d)), np.cos(w), np.sin(w), np.cos(2 * w), np.sin(2 * w)])
    for zz in (10000, 16000, 22000, 30000):
        i = int(np.argmin(abs(H - zz)))
        for k in "uvT":
            y = z[k][ok][iu][:, i].astype(float); y[y < -9000] = np.nan; g = np.isfinite(y)
            if g.sum() < 1000: continue
            r = np.full(len(y), np.nan); r[g] = y[g] - A[g] @ np.linalg.lstsq(A[g], y[g], rcond=None)[0]
            full = np.full(d[-1] - d[0] + 1, np.nan); full[d - d[0]] = r
            for lag in (1, 10):
                a, b = full[:-lag], full[lag:]; m = np.isfinite(a) & np.isfinite(b)
                if m.sum() > 500: out.setdefault((belt, zz, k, lag), []).append(np.corrcoef(a[m], b[m])[0, 1])
print("height list first/last", H[0], H[-1], "elev", el)
for b in ("0-23", "23-50", "50-90"):
    for zz in (10000, 16000, 22000, 30000):
        print(b, f"{zz/1000:.0f} km", "  ".join(f"{k} 1 d {np.median(out[b,zz,k,1]):.2f} 10 d {np.median(out[b,zz,k,10]):.2f}" for k in "uvT" if (b, zz, k, 10) in out), "stations", len(out.get((b, zz, "u", 1), [])))

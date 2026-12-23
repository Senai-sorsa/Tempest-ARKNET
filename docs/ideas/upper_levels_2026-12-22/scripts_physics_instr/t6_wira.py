"""Modern, independent check of the MERRA-2 24 h tide: WIRA-C microwave wind radiometer, 21 S Apr-Jun 2017 and 69 N Sep-Nov 2018 (one value per 2 h,
each averaged over 12 days, so the tide stays). MERRA-2 does not use it. Both are fit years; nothing is fitted here.
Per day: 24 h harmonic of the 12 values at each height; compared with the MERRA-2 tide (month, latitude, local time).
RULE (before the run): v, 40-66 km, at 21 S: slope of WIRA-C harmonic on MERRA-2 tide within 0.5-1.5 with CI above 0, AND taking the tide away
lowers the rms of the 24 h part by >= 20 %. 69 N is reported too (MERRA-2 tide is small and rockets were weak there). Bootstrap over 12-day blocks,
only about 7 per site, so CIs are rough. Second line: tide smoothed to 12 km vertical resolution (radiometer kernel, guessed width).
Extra, no rule: TIDI satellite v tide at 82.5-90 km (2002-21) next to the MERRA-2 tide at its top, by latitude: size and hour of maximum."""
from rk import *
w = np.load("data/raw/wira_d32.npz", allow_pickle=False); t = w["time"].astype("M8[s]"); assert t.max() < np.datetime64("2022-01-01")
zM = uf.geometric(uf.Z) / 1e3; H = np.arange(40, 71, 2.0)
K = np.exp(-0.5 * ((zM[:, None] - zM) / (12 / 2.355)) ** 2); K /= K.sum(1, keepdims=True); rng = np.random.default_rng(0)
print("MERRA-2 tide heights km", zM[0].round(1), "-", zM[-1].round(1))
for c in "vu":
    _, A = tide(c.upper()); A = np.nan_to_num(A)
    with np.load("data/kit/v3/d6/merra2_clim.npz", allow_pickle=False) as b: la = b["lat"]
    for s in ("MAIDO", "ALOMAR"):
        g = w["site"] == s; tt = t[g]; day = tt.astype("M8[D]"); lat, lon = float(w["lat"][g][0]), float(w["lon"][g][0]); L = ((tt - day).astype(float) / 3600 + lon / 15) % 24
        z, x = w["z_" + c][g] / 1e3, w[c][g].astype(float); X = np.full((g.sum(), H.size), np.nan)
        for i in range(len(X)):
            k = np.isfinite(x[i]) & np.isfinite(z[i])
            if k.sum() > 2: X[i] = np.interp(H, z[i][k], x[i][k], left=np.nan, right=np.nan)
        O, P, Q, D, V = [], [], [], [], []
        j = int(np.argmin(abs(la - lat)))
        for dd in np.unique(day):
            r = day == dd
            if r.sum() < 10: continue
            G = np.stack([np.ones(r.sum()), np.cos(2 * np.pi * L[r] / 24), np.sin(2 * np.pi * L[r] / 24), np.cos(4 * np.pi * L[r] / 24), np.sin(4 * np.pi * L[r] / 24)], 1)
            h = np.full((H.size, 5), np.nan)
            for n in range(H.size):
                k = np.isfinite(X[r, n])
                if k.sum() >= 10: h[n] = np.linalg.lstsq(G[k], X[r, n][k], rcond=None)[0]
            m = dd.astype("M8[M]").astype(int) % 12; O.append(h[:, 1:3]); V.append(np.hypot(h[:, 3], h[:, 4])); D.append(dd.astype(int))
            P.append(np.stack([np.interp(H, zM, A[m, :, j, i]) for i in (0, 1)], 1)); Q.append(np.stack([np.interp(H, zM, K @ A[m, :, j, i]) for i in (0, 1)], 1))
        O, P, Q, V = map(np.array, (O, P, Q, V)); B = (np.array(D) - min(D)) // 12; q = H <= 66
        def st(T, k): 
            a, b = O[k][:, q], T[k][:, q]; f = np.isfinite(a); return (a * b)[f].sum() / (b ** 2)[f].sum(), 100 * np.sqrt(((a - b)[f] ** 2).sum() / (a[f] ** 2).sum()) - 100, np.corrcoef(a[f], b[f])[0, 1]
        print(f"\n{c} {s} days {len(O)} blocks {len(np.unique(B))}, 24 h part, 40-66 km")
        for nm, T in (("MERRA-2 tide", P), ("smoothed 12 km", Q)):
            bs = np.array([st(T, np.concatenate([np.flatnonzero(B == u) for u in rng.choice(np.unique(B), len(np.unique(B)))]))[:2] for _ in range(1000)]); lo, hi = np.percentile(bs, [2.5, 97.5], 0); a = st(T, np.arange(len(O)))
            print(f"  {nm:15s} slope {a[0]:.2f} [{lo[0]:.2f}, {hi[0]:.2f}] | rms of 24 h part after removing it {a[1]:.1f} % [{lo[1]:.1f}, {hi[1]:.1f}] | r {a[2]:.2f}")
        hr = lambda e: (np.arctan2(e[:, 1], e[:, 0]) * 24 / (2 * np.pi)) % 24
        with np.errstate(all="ignore"): Om, Pm, Qm, Vm = np.nanmean(O, 0), P.mean(0), Q.mean(0), np.nanmean(V, 0)
        print("  km            ", " ".join("%8d" % h for h in H))
        for nm, e in (("WIRA-C", Om), ("MERRA-2", Pm), ("smoothed", Qm)): print(f"  {nm:14s}", " ".join("%4.1f@%3.0f" % (a, b) for a, b in zip(np.hypot(*e.T), hr(e))), "(m/s @ local hour of max)")
        print("  WIRA-C 12 h   ", " ".join("%8.1f" % v for v in Vm))
b = np.load("data/kit/v3/e12/e12b_tidi_v1_clim.npz", allow_pickle=False); F = np.exp(2j * np.pi * (np.arange(8) * 3 + 1.5) / 24); _, A = tide("V")
print("\nTIDI v 24 h tide (year mean vector over months), m/s @ hour, against MERRA-2 at", zM[-3:].round(1))
for i in range(4, 14):
    c = b["lat_edges"][i:i + 2].mean(); x = 2 * (b["v_mlt"][:, i] * F[None, :, None]).mean(1); T = np.nanmean(x, 0); j = int(np.argmin(abs(la - c))); m = np.nanmean(A[:, -3:, j, 0] + 1j * A[:, -3:, j, 1], 0)
    sh = lambda e: " ".join("%5.1f@%2.0f" % (abs(k), (np.angle(k) * 24 / 2 / np.pi) % 24) for k in e); print(f"  lat {c:5.0f} | MERRA-2 {sh(m)} | TIDI 82.5 85 87.5 90: {sh(T)}")

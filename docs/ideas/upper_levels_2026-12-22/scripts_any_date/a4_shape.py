"""Vertical shape of the any-date spread above 34 km: how much do profiles change over 2, 4, 8, 16 km? Usage: a4_shape.py <coldir> <rocket_served2.npz>
Compares E[(e(z+lag)-e(z))^2] of observed departures (obs minus the 51-column mean) with the chain: between columns + F1a noise (L 6 km) + the a3 extra noise with L = 2, 4, 6, 10 km.
READ-OFF (set before): ratio chain / observed near 1 at every lag is right; the L nearest 1 over lags 2-8 km on SABER, lidar and rockets together is taken. Look only, nothing fitted but L."""
import sys, os
sys.argv = [sys.argv[0], "x"] + sys.argv[1:]; src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "a3_width.py")).read().split("P, M, V, Y = mix(DF)")[0]; exec(src)
P, M, V, Y = mix(DR); c = cell(P); W = np.ones((len(P), 51)); LAG = [1, 2, 4, 8]
def go(nm, c, m, s, y):
    t, _ = fit(c, m, s, y, np.ones(m.shape[:2])); mu = m.mean(1); e = y - mu
    for h in BANDS + [(36, 76)]:
        out = []
        for l in LAG:
            k = [a for a in np.where(bi(*h))[0] if a + l < 21]
            if not k: out.append(f"lag {2*l}: -"); continue
            k = np.array(k); D = e[:, k + l] - e[:, k]; D = D - np.nanmean(D, 0); g = np.isfinite(D); obs = np.nanmean(D ** 2); dm = (m[:, :, k + l] - mu[:, None, k + l]) - (m[:, :, k] - mu[:, None, k])
            b = ((dm ** 2).sum(1) / 50)[g].mean(); r = lambda L: np.exp(-.5 * (2 * l / L) ** 2); sq = lambda s, L: s[..., k + l] ** 2 + s[..., k] ** 2 - 2 * r(L) * s[..., k + l] * s[..., k]
            f1 = sq(s.astype(float), 6.).mean(1)[g].mean(); out.append(f"lag {2*l}: obs {obs**.5:.1f} chain/obs var {(b+f1)/obs:.2f} +noise " + " ".join(f"L{L} {(b + f1 + sq(t, L)[c][g].mean())/obs:.2f}" for L in (2, 4, 6, 10)))
        print(f"{nm} {h[0]}-{h[1]} km " + " | ".join(out), flush=True)
ok = lambda y: np.where((y > 150) & (y < 330), y, np.nan)
for kind, q in (("saber", 0), ("lidar", 1)): s = load(kind, 2022, 2023); i = np.where(P[:, 0] == q)[0]; go(kind + " T", c[i], M[i, :, 0], V[i, :, 0], ok(s["y"][P[i, 1].astype(int)]))
r = np.load(RK); sl = np.clip(np.floor(r["doy"].astype(float) / 365.25 * 36).astype(int), 0, 35); hh = (r["hour"] >= 6) & (r["hour"] < 18); i0 = np.where(P[:, 0] == 2)[0]; key = {tuple(np.round(P[a, 2:6], 1)): a for a in i0}
i = np.array([key[tuple(np.round([float(np.round(a, 1)), float(np.round(b, 1)), g, e], 1))] for a, b, g, e in zip(r["lat"], r["lon"], sl, hh)]); sb = np.sort(np.random.default_rng(0).permutation(len(i))[:6000]); i = i[sb]
for v, nm in ((1, "u"), (2, "v")): go("rockets " + nm, c[i], M[i, :, v], V[i, :, v], r["Y"][sb][:, v - 1].astype(float))

"""B6: shape of z = r / sd in 2022 (and 2021) by lead; errors by hour, half-year and region; prize of the right shape.
Shape test: quantiles of z per cell and lead group from 2021 replace the normal ones (39 quantiles, pinball mean = CRPS up to a constant).
Kill rule (before the run): shape counts when the pinball mean falls >= 1 % with a 95 % interval below 0."""
import numpy as np
from scipy.stats import norm
from gapv import *
tau = np.arange(1, 40) / 40; q0 = norm.ppf(tau)
print("lead cell | mean z, rms z, excess kurtosis, P(z<-1.645), P(z>1.645) %, P(|z|>3) % (normal .27), P(|z|>4) per 1e5 (6) in 2022 | shape prize %")
for var in VAR:
    A, B = loadv(2021, var), loadv(2022, var); z = {y: S["r"] / S["sd"] for y, S in ((2021, A), (2022, B))}
    for ln, ls in {"d1": [0], "d2-3": [1, 2], "d4-6": [3, 4, 5], "d7-10": [6, 7, 8, 9]}.items():
        for c, j in CV[var].items():
            x, y = z[2022][:, ls][..., j], z[2021][:, ls][..., j]; f = x[np.isfinite(x)]; q1 = np.quantile(y[np.isfinite(y)], tau); sd = B["sd"][:, ls][..., j]
            def pb(q):
                t = 0
                for a, b in zip(tau, q): t = t + np.where(x < b, (1 - a) * (b - x), a * (x - b)) * sd
                return t
            s1 = np.sqrt(np.nanmean(y ** 2)); m1 = np.nanmean(y); p0 = pb(q0)
            print(f"{ln:6s} {c:8s} | {f.mean():+.3f} {np.sqrt((f**2).mean()):.3f} {((f-f.mean())**4).mean()/f.var()**2-3:5.2f} {100*(f<-1.645).mean():5.2f} {100*(f>1.645).mean():5.2f} {100*(abs(f)>3).mean():5.2f} {1e5*(abs(f)>4).mean():6.0f} | {g(boot(pb(q1), p0))} | shift+scale only {g(boot(pb(m1 + q0 * np.sqrt(s1**2 - m1**2)), p0))}")
    lat, lon = A["lat"], (A["lon"] + 180) % 360 - 180
    R = {"N America": (lat > 25) & (lon < -50), "S America": (lat < 13) & (lon < -34) & (lon > -90) & (lat > -60), "Europe": (lat > 35) & (lon > -25) & (lon < 45), "Africa": (lat < 35) & (lat > -36) & (lon > -20) & (lon < 52),
         "Asia N": (lat > 35) & (lon >= 45), "Asia S": (lat <= 35) & (lat > 0) & (lon >= 60), "Oceania": (lat <= 0) & (lat > -60) & (lon > 90), "Antarctic": lat <= -60}
    hr = lambda S: S["valid"].astype("datetime64[h]").astype(int) % 24; mo = lambda S: S["valid"].astype("datetime64[M]").astype(int) % 12 + 1
    print("\nmean z / rms z, days 1-3 then 7-10, 2021 | 2022")
    def row(n, mc, mp):
        for c in ("u 0-1", "u 5-12", "u 12-18", "v 5-12", "T 0-1", "T 1-5", "T 5-12", "T 12-18", "RH 0-1", "RH 5-12"):
            if c not in CV[var]: continue
            j = CV[var][c]; o = []
            for ls in ([0, 1, 2], [6, 7, 8, 9]):
                for y, S in ((2021, A), (2022, B)):
                    x = z[y][mc(S)][:, ls][:, :, mp][..., j]; o.append(f"{np.nanmean(x):+.2f}/{np.sqrt(np.nanmean(x**2)):.2f}")
            print(f"{n:10s} {c:8s} {o[0]} | {o[1]}    {o[2]} | {o[3]}")
    al = np.ones(400, bool)
    for h in (0, 6, 12, 18): row(f"{h:02d} UTC", lambda S: hr(S) == h, al)
    for n, ms in {"DJF": (12, 1, 2), "MAM": (3, 4, 5), "JJA": (6, 7, 8), "SON": (9, 10, 11)}.items(): row(n, lambda S: np.isin(mo(S), ms), al)
    for n, m in R.items(): row(f"{n} {m.sum()}", lambda S: hr(S) >= 0, m)

"""The s1.179 / s1.187 T noise tables switch at |lat| 25 and 50 deg, at the equator and on 1 Nov / 1 May: with one seed along a flight path or across days the same member jumps there.
weights(lat, doy) (n, 6): straight-line in |lat| between belt centres 12.5 / 37.5 / 65 deg, cosine in season (peak 31 Jan), both calendars mixed within 15 deg of the equator. Noise = sum w_k (eps @ chol_k.T): needs no new fit.
RULE (before the run): rms change of the noise per 0.2 deg or 1 day <= .1 K at every level (F1a sd held); T CRPS 36-76 km within .3 % of the hard cells on SABER, MLS, lidar in 2019-21 (2022-23 printed only)."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
MID = [12.5, 37.5, 65.]


def weights(lat, doy):
    lat = np.asarray(lat, float); a = np.abs(lat)
    wb = np.stack([np.interp(a, MID, np.eye(3)[k]) for k in range(3)], 1)
    c = np.cos(2 * np.pi * (np.asarray(doy, float) - 31) / 365.25) * np.clip(lat / 15, -1, 1)      # +1 own winter, -1 own summer
    w = np.stack([.5 - .5 * c, .5 + .5 * c], 1)
    return (wb[:, :, None] * w[:, None]).reshape(len(a), 6)


def hard(lat, doy):
    m = np.clip((np.asarray(doy, float) / 30.44).astype(int), 0, 11); win = np.isin((m + 6 * (lat < 0)) % 12, [10, 11, 0, 1, 2, 3])
    return np.eye(6)[np.digitize(abs(lat), [25, 50]) * 2 + win]


if __name__ == "__main__":
    from common import *
    L = np.load(os.path.join(HERE, "..", "scripts_any_date", "t_shape.npz"))["chol"]; mix = lambda w: np.einsum("nk,kij->nij", w, L)
    d = load("saber", 2019, 2021); sm = predict(d)[2][:, 0].mean(0)
    la = np.arange(-80, 80.01, .2); D = np.arange(1, 366.); size = lambda x: (np.sqrt((np.diff(x, axis=0) ** 2).sum(2)) * sm).max()
    for nm, W in (("hard", hard), ("smooth", weights)):
        print(f"{nm}: largest rms change of the noise per 0.2 deg {max(size(mix(W(la, np.full(len(la), q)))) for q in range(15, 366, 30)):.2f} K, per day {max(size(mix(W(np.full(365, l), D))) for l in (-65., -40., -10., 10., 40., 65.)):.2f} K")
    for y0, y1 in ((2019, 2021), (2022, 2023)):
        for kind in ("saber", "mls", "lidar"):
            d = load(kind, y0, y1); _, m, s = predict(d); m, s = m[:, 0], s[:, 0]; y = np.where((d["y"] > 150) & (d["y"] < 330), d["y"], np.nan)
            sd = {"base": s} | {nm: s * np.sqrt((mix(W(d["lat"].astype(float), d["doy"])) ** 2).sum(2)) for nm, W in (("hard", hard), ("smooth", weights))}
            cr = {k: np.nanmean(crps_g(y - m, 0., v), 1) for k, v in sd.items()}; q = boot_ratio(cr["smooth"], cr["hard"], d["day"]); p = boot_ratio(cr["smooth"], cr["base"], d["day"])
            print(kind, y0, f"smooth vs hard {q[0]:+.2f} [{q[1]:+.2f},{q[2]:+.2f}] %, vs served {p[0]:+.1f} [{p[1]:+.1f},{p[2]:+.1f}] %", "size seen/drawn by belt hard, smooth", [[round(float(np.sqrt(np.nanmean((((y - m) / sd[k])[g]) ** 2))), 2) for g in (abs(d["lat"]) < 25, (abs(d["lat"]) >= 25) & (abs(d["lat"]) < 50), abs(d["lat"]) >= 50) if g.sum() > 50] for k in ("hard", "smooth")])

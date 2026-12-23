"""Is the joint draw too rough on the 1 km grid? Bend size (|x(h+dz) - 2x(h) + x(h-dz)|) drawn / seen by the median, rms and quantiles over flights, dz 1, 2, 3 km; and the seen median by sensor and by period.
Usage: w20_rough1km.py <drawn arrays npz>"""
import sys, numpy as np
d = dict(np.load(sys.argv[1])); x, y, hi = d["joint"], d["yh"], d["hi"]
for dz in (1, 2, 3):
    b = lambda a: np.abs(a[..., 2 * dz:] - 2 * a[..., dz:-dz] + a[..., :-2 * dz]); X, Y = b(x), b(y); hc = hi[dz:-dz]
    for z0, z1 in ((38, 46), (46, 56), (56, 64), (64, 70), (70, 75)):
        g = (hc >= z0) & (hc < z1); o = []
        for c in (0, 1):
            p, q = X[:, c][..., g].ravel(), Y[:, c][:, g].ravel(); q = q[np.isfinite(q)]; o.append("uv"[c] + " " + " ".join(f"{np.quantile(p, s) / np.quantile(q, s):.2f}" for s in (.1, .25, .5, .75, .9, .99)) + f" rms {np.sqrt((p**2).mean() / (q**2).mean()):.2f} zero share seen {(q < .02).mean():.2f}")
        print(f"dz {dz} {z0}-{z1} km drawn/seen at 10/25/50/75/90/99 %:", " | ".join(o))
    # between-flight spread: rms bend per flight, 38-60 km
    g = (hc >= 38) & (hc < 60); f = np.sqrt(np.nanmean(Y[..., g] ** 2, -1)).mean(1); fx = np.sqrt((X[..., g] ** 2).mean(-1)).mean(1); f = f[np.isfinite(f)]
    print("   rms bend per flight 10/50/90 % seen", np.quantile(f, [.1, .5, .9]).round(2), "drawn", np.quantile(fx, [.1, .5, .9]).round(2))

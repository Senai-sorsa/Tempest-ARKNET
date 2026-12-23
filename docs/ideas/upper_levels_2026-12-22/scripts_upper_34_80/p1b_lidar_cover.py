"""Recount of lidar coverage: p1_bias counted rows with a missing prediction as misses. Scorecard, no pass rule."""
from common import *
from common import ZO, load, predict, np
for per in ((2016, 2021), (2022, 2023)):
    d = load("lidar", *per); _, mu, sd = predict(d)
    y = np.where((d["y"] > 150) & (d["y"] < 320), d["y"], np.nan)
    z = (mu[:, 0] - y) / sd[:, 0]
    bad = ~np.isfinite(mu[:, 0]).all(1)
    print(per, "rows", len(y), "with missing prediction", bad.sum(), "missing inputs per variable T U V O3 lnp", [int((~np.isfinite(d["X"][:, i, :9])).any(1).sum()) for i in range(5)])
    print("  cover90 38..74", " ".join("%.2f" % x for x in np.nanmean(np.where(np.isfinite(z), np.abs(z) < 1.645, np.nan), 0)[1::2]), "n", np.isfinite(z).sum(0)[1::2])
    for g in np.unique(np.round(d["lat"])): print("   lat", g, "rows", (np.round(d["lat"]) == g).sum(), "used", (np.isfinite(z).any(1) & (np.round(d["lat"]) == g)).sum())

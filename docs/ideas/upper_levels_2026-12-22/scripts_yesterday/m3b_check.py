"""Why is the gain on the GFS rows twice that of m2? Runs m3 (lag 4 h) and then: latitude of the rows, control with departures taken from another date (same season half), gain with the MLS minus SABER offset per latitude belt + season removed, and by date."""
import os, sys
HD = os.path.dirname(os.path.abspath(__file__)); sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], "4"]
__file__ = os.path.join(HD, "m3_on_gfs.py"); src = open(__file__).read(); exec(src)
print("lat quantiles", np.percentile(R["lat"], [0, 5, 25, 50, 75, 95, 100]).round(0), "rows |lat|<25:", int((abs(R["lat"]) < 25).sum()))
for e in np.unique(q)[:4]:
    d = np.load(f"{G}/r_{dates[e]}_24.npz"); k = d["kind"] == 1; k0 = d["kind"] == 0; print(dates[e], "file rows SABER", k.sum(), "MLS", k0.sum(), "| SABER |lat|<25", (abs(d["lat"][k]) < 25).sum(), "MLS", (abs(d["lat"][k0]) < 25).sum(), "finite y at 60 km", np.isfinite(d["y"][k][:, 0, 21]).sum())
er = R["y"] - R["g3"]; h = R["h"]
def stat(nm, e_, h_, k): 
    out = []
    for z in (0, 3, 6, 9, 12, 15, 18, 20):
        g = k & np.isfinite(e_[:, z]) & np.isfinite(h_[:, z]); out.append(np.corrcoef(e_[g, z], h_[g, z])[0, 1])
    print(f"{nm:44s}", np.round(out, 2))
print("corr of SABER - gfs34 with the MLS departure at", ZO[[0, 3, 6, 9, 12, 15, 18, 20]] if 'ZO' in globals() else ""); stat("all rows", er, h, al)
g = (np.digitize(R["lat"], [-50, 0, 50]) * 100 + q).astype(int); dm = lambda x: x - np.stack([np.nanmean(x[g == v], 0) for v in np.unique(g)])[np.unique(g, return_inverse=True)[1]]
stat("within date x belt (map structure only)", dm(er), dm(h), al); stat("belt means only", er - dm(er), h - dm(h), al)
rng = np.random.default_rng(0); sh = h.copy()
for e in np.unique(q):                      # control: same belt, another date in the same half of the year
    for b in range(4):
        i = np.flatnonzero(g == b * 100 + e); s = np.flatnonzero((g // 100 == b) & (q != e) & (np.abs((day[q] - day[e]) % 365.25 - 0) % 330 < 35 + 30))
        if len(i): sh[i] = h[rng.choice(s, len(i))] if len(s) else 0
stat("control: other date, same belt and season", er, sh, al)

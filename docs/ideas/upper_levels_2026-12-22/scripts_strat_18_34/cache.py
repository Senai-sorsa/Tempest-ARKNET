"""Subsample of strat_rows.npz (<= 2023), streamed height by height; int16 as stored. Usage: cache.py <cache dir>
grp 0 = other stations 1991-2020 (the net's training pool, cap per station), 1 = other stations 2021 (the net's validation year: used for its noise matrix, not for its weights),
2 = comparison stations 1991-2021 (never trained on), 3 = comparison stations 2022-23 (DEV, look only). 2024+ rows are dropped unread."""
import os, sys, zipfile, numpy as np
sys.path[:0] = [".", "scripts/global"]
import strat_ext as SE
F = "data/train/strat_rows.npz"; z = np.load(F); d = {k: z[k] for k in ("time", "st", "station", "lat", "lon", "elev")}
yr = (d["time"].astype("datetime64[Y]").astype(int) + 1970).astype("i2"); tst = SE.test_station_mask(d)[d["st"]]; rng = np.random.default_rng(0)
def cap(m, n):
    i = rng.permutation(np.flatnonzero(m)); s = d["st"][i]; o = np.argsort(s, kind="stable"); s = s[o]; i = i[o]
    r = np.arange(len(s)) - np.searchsorted(s, s); return i[r < n]
G = [cap(~tst & (yr <= 2020), 900), cap(~tst & (yr == 2021), 250), cap(tst & (yr <= 2021), 5000), cap(tst & (yr >= 2022) & (yr <= 2023), 600)]
need = np.concatenate(G); grp = np.concatenate([np.full(len(g), k, "i1") for k, g in enumerate(G)]); o = np.argsort(need); need, grp = need[o], grp[o]; assert yr[need].max() <= 2023
print([len(g) for g in G], [len(set(d["st"][g])) for g in G], flush=True); X = {}
for v in ("u", "v", "T", "lnp"):
    with zipfile.ZipFile(F).open(v + ".npy") as f:
        np.lib.format.read_magic(f); sh, fo, dt = np.lib.format.read_array_header_1_0(f); assert fo and dt.itemsize == 2
        X[v] = np.empty((len(need), sh[1]), "i2")
        for j in range(sh[1]): X[v][:, j] = np.frombuffer(f.read(2 * sh[0]), dt)[need]
    print(v, flush=True)
ok = np.all([(X[v][:, [0, 2, 4]] != SE.MISSING).all(1) for v in "uvT"], 0); need = need[ok]; print("kept", ok.sum(), np.bincount(grp[ok]))
q = SE.qbo_at(SE.qbo_table(), d["time"][need])
np.savez(os.path.join(sys.argv[1], "s34_rows.npz"), heights=z["heights"], station=d["station"], grp=grp[ok], qbo=q, **{k: d[k][need] for k in ("time", "st", "lat", "lon", "elev")}, **{v: X[v][ok] for v in X})

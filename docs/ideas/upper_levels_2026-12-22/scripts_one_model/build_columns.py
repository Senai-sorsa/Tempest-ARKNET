"""Whole MERRA-2 columns 9-74 km from data/raw/merra2_d6 (every 10th day, 00 and 12 UTC): 100 random columns per time,
chance ~ cos(lat). One file per year: X (n, 3 [T U V], 38 heights), lnp at 9 / 18 / 34 km, lat, lon, hour, day; and the zonal
mean of T and U per day (91 lat x 38 heights). Years given on the command line, never after 2023. No fitting here."""
import os, sys, time
import numpy as np, h5py
C = os.environ["OM_CACHE"]
Z = np.r_[np.arange(9, 19), np.arange(20, 75, 2)] * 1000.0
def interp(h, f, z=Z):                      # h (L, N) falling with L, f (k, L, N) -> (k, Z, N); ends held (74 km can be 50 m short)
    h = h[::-1]; f = f[:, ::-1]; L = len(h)
    k = np.clip((h[None] < z[:, None, None]).sum(1), 1, L - 1); h0, h1 = np.take_along_axis(h, k - 1, 0), np.take_along_axis(h, k, 0)
    w = np.clip((z[:, None] - h0) / (h1 - h0), 0, 1)
    return np.stack([np.take_along_axis(g, k - 1, 0) * (1 - w) + np.take_along_axis(g, k, 0) * w for g in f])
if __name__ == "__main__":
    os.makedirs(C, exist_ok=True); t0 = time.time()
    for y in range(int(sys.argv[1]), int(sys.argv[2]) + 1):
        assert 1991 <= y <= 2023; p = f"{C}/col_{y}.npz"
        if os.path.exists(p): continue
        o = {k: [] for k in ("X", "lnp", "lat", "lon", "hour", "day", "zm", "zmday", "short")}
        for f in sorted(q for q in os.listdir("data/raw/merra2_d6") if q.startswith(str(y)) and q.endswith(".nc4")):
            d = np.datetime64(f"{f[:4]}-{f[4:6]}-{f[6:8]}"); r = np.random.default_rng(int(f[:8]))
            with h5py.File("data/raw/merra2_d6/" + f, "r") as ds:
                la, lo = ds["lat"][:].astype(float), ds["lon"][:].astype(float); A = {v: ds[v][:] for v in ("T", "U", "V", "H", "PL")}
            LA, LO = (g.ravel() for g in np.meshgrid(la, lo, indexing="ij")); w = np.where(np.abs(LA) > 88.5, 0, np.cos(np.radians(LA)))
            for t in range(2):
                B = {v: a[t].reshape(a.shape[1], -1) for v, a in A.items()}; j = np.sort(r.choice(w.size, 100, replace=False, p=w / w.sum()))
                x = interp(B["H"][:, j], np.stack([B["T"][:, j], B["U"][:, j], B["V"][:, j], np.log(B["PL"][:, j])]))
                o["X"].append(x[:3].transpose(2, 0, 1).astype("f4")); o["lnp"].append(x[3][[0, 9, 17]].T.astype("f4")); o["short"].append(B["H"][0, j] < 73900)
                o["lat"].append(LA[j].astype("f4")); o["lon"].append(LO[j].astype("f4")); o["hour"].append(np.full(100, 12 * t, "i1")); o["day"].append(np.full(100, d.astype(int)))
            m = {v: a.mean((0, 3)) for v, a in A.items()}; o["zm"].append(interp(m["H"], np.stack([m["T"], m["U"]])).astype("f4")); o["zmday"].append(d.astype(int))
        assert abs(Z[17] - 34000) < 1 and Z[9] == 18000
        np.savez(p, zml=la, Z=Z, **{k: (np.stack(v) if k in ("zm", "zmday") else np.concatenate(v)) for k, v in o.items()})
        print(y, len(o["zm"]), "days, short tops", np.concatenate(o["short"]).mean(), round(time.time() - t0), "s", flush=True)

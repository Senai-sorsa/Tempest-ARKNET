"""Second look at clim_blend.py on b5 cases of 2021 only (the 1991-2020 climatology holds none of them; 2019-20 cases are inside it and are left out). Raw 3-seed swap members, no lapse map. 2021 is a fine-tune year,
so the net has seen it: this can only make the blend look WORSE. w0 = 0.3 fixed. RULE set first: confirmed if T 0-1 km gains with CI < 0 on a, b and c."""
from headroom import *
from eb_station_scale import fair
w = np.clip((2000 - H) / 1000, 0, 1)
CL = load("b5_cases.csv", "b5_truth.npz", "b5_clim.npz", 2021)[2]["T"]
for r_ in "abc":
    cd, Y, X = load("b5_cases.csv", "b5_truth.npz", f"b5_lr4nf4k_msw3{r_}.npz", 2021); yr = pd.to_datetime(cd.time_utc).dt.year.to_numpy(); m = yr == 2021
    x = X["T"][m].astype(float); y = Y["T"][m]; c = CL[m]; sd = cd.station.to_numpy()[m]; ok = np.isfinite(c).all(1); q = np.where(ok[:, None], np.sort(c, 1), np.sort(x, 1)); z = x + .3 * w * (np.take_along_axis(q, rk(x), 1) - x)
    a, b = fair(z, y), fair(x, y)
    for bn, j in BD.items():
        if bn.startswith(("0-1", "1-5")):
            A, B = np.nanmean(a[:, j], 1), np.nanmean(b[:, j], 1); print(r_, "T", bn, "n", len(B), "stations", len(np.unique(sd)), "%+.2f [%+.2f,%+.2f]" % tuple(100 / np.nanmean(B) * k for k in EG.boot(A - B, sd, np.random.default_rng(3))), flush=True)

"""g1_rows.py with the missing low levels filled. FAULT FOUND 2026-12-23: the GFS files start at 70 hPa (17.3-18.7 km), so (1) gfs34 was NaN above 34 km for nearly every column
between 50S and 50N and the s1.173 scores above 34 km held cold polar columns only, (2) the chain got the 70 hPa value held constant at 16-18 km. Repair without a download: MERRA-2 of the same hour
at 150, 100 and 85 hPa (heights shifted so that they join the GFS 70 hPa height). The chain so gets a TRUE 16-18 km column at every lead: this favours the baseline, the GFS gain is a lower limit.
gfs34 takes from MERRA-2 only the share of its 18 km value that lies under 70 hPa. Usage as g1_rows.py: OUT part nparts"""
import os, sys
HERE0 = os.path.dirname(os.path.abspath(__file__)); __file__ = os.path.join(HERE0, "g1_rows.py"); src0 = open(__file__).read().split('if __name__ == "__main__":'); exec(src0[0])
import xarray as xr
PL_ = (150., 100., 85.); grib0 = grib
def grib(p, la, lo):
    g = grib0(p, la, lo); day = re.search(r"valid(\d{8})", p)[1]; hh = int(re.search(r"valid\d{8}(\d\d)", p)[1])
    with xr.open_dataset(f"data/raw/merra2_d6/{day}.nc4") as d:
        k = int(np.flatnonzero(d["time"].dt.hour.values == hh)[0]); a = {v: d[v][k].values.astype(float) for v in ("T", "U", "V", "H", "PL")}; lat, lon = d["lat"].values, d["lon"].values
    i = np.abs(lat[None] - np.asarray(la)[:, None]).argmin(1); j = np.abs((lon[None] - np.asarray(lo)[:, None] + 180) % 360 - 180).argmin(1); c = {v: x[:, i, j] for v, x in a.items()}
    if np.nanmax(c["PL"]) > 2000: c["PL"] = c["PL"] / 100.
    at = lambda v, q: np.array([np.interp(np.log(q), np.log(c["PL"][:, n]), c[v][:, n]) for n in range(len(la))])         # PL rises with the level index
    assert (np.diff(c["PL"], axis=0) > 0).all() and c["PL"].max(0).min() > 160.; i70 = int(np.flatnonzero(np.isclose(g["p"], 70.))[0]); dh = g["gh"][:, i70] - at("H", 70.)
    assert i70 == 0 and np.nanmax(abs(dh)) < 900, (i70, np.nanmax(abs(dh)))
    new = dict(p=np.r_[PL_, g["p"]], orog=g["orog"]); 
    for s, v in (("t", "T"), ("u", "U"), ("v", "V"), ("gh", "H")): new[s] = np.concatenate([np.stack([at(v, q) + (dh if s == "gh" else 0) for q in PL_], 1).astype(np.float32), g[s]], 1)
    return new
exec("if True:" + src0[1])

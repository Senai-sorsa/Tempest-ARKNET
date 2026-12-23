"""0oe copy of the scratch dev_vs.py + env TRUTH. Rough-terrain quarter (station tf_sd8 >= 82 m, as exp_I5b_oro) of the DEV bench for the given arms. Scratch, read-only."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
import rebuild_bench as RB, rebuild_exp as RE
import add_terrain_fine_feature as TF
c, y, m, cl = RB.load()
TR = os.environ.get("TRUTH")   # 0oe C8: alternative truth file, same cases and order as dev_truth.npz; cases it lacks are dropped
if TR:
    z = np.load(TR); assert list(z["case"]) == c.case.tolist()
    y = {v: z[v].astype(float) for v in RB.EG.VARS}
    print(f"truth {TR}")
dev = c.year.isin([2022, 2023]).to_numpy()
st = c.groupby("station")[["lat", "lon"]].median()
tf = TF.values(st.lat.to_numpy(), st.lon.to_numpy())
sd8 = dict(zip(st.index, tf[:, list(TF.TF_NAMES).index("tf_sd8")]))
rough = np.ones(len(c), bool) if os.environ.get("ALLDEV") else c.station.map(sd8).to_numpy() >= 82.0
mask = dev & rough & (np.all([np.isfinite(y[v]).any(1) for v in y], 0) if TR else True)
sea = os.environ.get("DEVSEASON")   # opt-in (0j6): warm = local Apr-Sep (months flipped south of the equator), cold = the rest; unset = all (as before)
if sea:
    mo = c.time_utc.str[5:7].astype(int).to_numpy(); mo = np.where(c.lat.to_numpy() < 0, (mo + 5) % 12 + 1, mo)
    assert ((mo >= 1) & (mo <= 12)).all() and list((np.array([1, 7, 12]) + 5) % 12 + 1) == [7, 1, 6]   # south flip: Jan->Jul, Jul->Jan, Dec->Jun
    mask &= ((mo >= 4) & (mo <= 9)) == (sea == "warm")
print(f"rough-terrain quarter: tf_sd8 >= 82 m: {mask.sum()} DEV cases, {c.station[mask].nunique()} stations")
arms = sys.argv[1:]
mods = {k: RB.load_model(k, c) for k in arms}
RE.report(f"rough-terrain quarter (n = {mask.sum()})", mods, y, mask, c.station.to_numpy(), base=arms[0], tw=True)

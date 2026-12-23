"""RV10 (read-only): are the B5 bench cases (2019-21) inside ra78h_tz1k's fine-tune training rows?
Match = same site (|dlat|,|dlon| <= TOL = 0.2 deg: cond lat/lon are the 0.25-deg store grid point) and row_time within +-1 h; train/val masks from tempest.generator.train.split
with the ra78h config (val_block_frac 0.1, MAXY 2021). Self-check: split masks are disjoint."""
import numpy as np, pandas as pd
from tempest.generator.train import split
TOL = 0.2

ft = np.load("data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25.npz", allow_pickle=True, mmap_mode="r")
base = np.load("data/train/rebuild_balloon_ft_uvrh.npz", allow_pickle=True, mmap_mode="r")
names = [str(n) for n in ft["cond_names"]]
cond, year = np.asarray(ft["cond"]), np.asarray(base["year"])
keep = year <= 2021
tr, va = split(year[keep], cond[keep], names, {"val_block_frac": 0.1})
assert not (tr & va).any()
idx = np.flatnonzero(keep)
lat, lon = cond[idx, names.index("lat")], cond[idx, names.index("lon")]
t = pd.to_datetime(pd.Series(np.asarray(base["row_time"])[idx]), format="%Y-%m-%dT%H").values
cs = pd.read_csv("data/kit/rebuild/b5_cases.csv")
st = {"train": 0, "val": 0, "gap": 0, "none": 0}
per = []
for _, r in cs.iterrows():
    m = (np.abs(lat - r.lat) <= TOL) & (np.abs(((lon - r.lon + 180) % 360) - 180) <= TOL)
    m &= np.abs(t - np.datetime64(pd.Timestamp(r.time_utc))) <= np.timedelta64(1, "h")
    k = np.flatnonzero(m)
    s = "none" if not len(k) else "train" if tr[k].any() else "val" if va[k].any() else "gap"
    st[s] += 1; per.append(s)
n = len(cs)
print("B5 cases", n, {k: f"{v} ({100*v/n:.1f} %)" for k, v in st.items()})
cs["split"] = per
print(cs.groupby("year").split.value_counts().unstack(fill_value=0))
# site-level: is the station present in training rows at all (any time)?
sites = cs.drop_duplicates("station")
ins = sum(((np.abs(lat[tr] - r.lat) <= TOL) & (np.abs(((lon[tr] - r.lon + 180) % 360) - 180) <= TOL)).any() for _, r in sites.iterrows())
print(f"B5 stations with any training row: {ins}/{len(sites)}")
cs[["case", "split"]].to_csv("data/kit/rebuild/rv10_b5_split.csv", index=False)

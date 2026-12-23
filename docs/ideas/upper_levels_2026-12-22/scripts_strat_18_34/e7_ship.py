"""Fairness check: the shipped strat_v2_fit2021 against the small replicas on the same 2021 rows (fold 6: grp 1 and 2; neither has trained on 2021, the shipped net did use grp 1 of 2021 to stop training and to fit its noise).
RULE: the replica 'base' counts as a fair stand-in if its CRPS is within 2 % of the shipped net for every variable. Then each variant is listed against the shipped net itself (CI from 14-day blocks, one year only = a look)."""
from lib import *
S = os.environ["S34"]; b = np.load(f"{S}/p_base_6.npz"); X, Y = xy(b["i"]); mu, sd = EXT.predict(X); c0 = crps_g(Y, mu, sd); g = M["time"][b["i"]].astype("datetime64[D]").astype(int) // 14
for v in ("base", "state1", "state30", "mix", "eof", "knn"):
    p = f"{S}/p_{v}_6.npz"
    if not os.path.exists(p): print(v, "not run"); continue
    z = np.load(p); c = z["crps"] if "crps" in z.files else crps_g(Y, z["mu"], z["sd"]); assert (z["i"] == b["i"]).all() if "i" in z.files else len(c) == len(c0)
    print(f"{v:8s}", " | ".join(vv + " " + " ".join("%s %+.1f [%+.1f,%+.1f]" % ((bb,) + boot(np.nanmean((c - c0)[:, cols(vv, bb)], 1), g, np.nanmean(c0[:, cols(vv, bb)], 1))) for bb in BAND) for vv in VARS))
